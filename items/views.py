from datetime import date
from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import EmailLoginForm, ItemForm, RegisterForm
from .models import Item
from .matching import match_items

HOME_LIMIT = 6


# ---------- helpers ----------
def _url(name, **kw):
    """reverse(name) + '?a=1&b=2' using only the non-empty values."""
    params = urlencode({k: v for k, v in kw.items() if v})
    return reverse(name) + ('?' + params if params else '')


def _clean_kind(value):
    return value if value in ('lost', 'found') else None


def _search(qs, q):
    return qs.filter(Q(title__icontains=q) | Q(description__icontains=q) |
                     Q(location__icontains=q) | Q(category__icontains=q))


def staff_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):

        print("USERNAME:", request.user.username)
        print("STAFF:", request.user.is_staff)
        print("SUPERUSER:", request.user.is_superuser)

        if not request.user.is_staff:
            messages.warning(request, 'That page is for admins only.')
            return redirect('home')

        return view(request, *args, **kwargs)

    return wrapper


def _manageable_item(request, pk):
    """An item the current user may change: their own report, or any report if admin."""
    item = get_object_or_404(Item, pk=pk)
    if not (request.user.is_staff or item.reported_by_id == request.user.id):
        raise Http404
    return item


def _back(request, never_prefix=None):
    nxt = request.POST.get('next', '')
    ok = nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()},
                                                 require_https=request.is_secure())
    if ok and not (never_prefix and nxt.startswith(never_prefix)):
        return redirect(nxt)
    return redirect('admin_panel' if request.user.is_staff else 'dashboard')


# ---------- public pages ----------
def home(request):
    kind = _clean_kind(request.GET.get('type'))
    qs = Item.objects.filter(status='open')
    if kind:
        qs = qs.filter(item_type=kind)
    total = qs.count()
    return render(request, 'index.html', {
        'items': qs[:HOME_LIMIT], 'kind': kind, 'has_more': total > HOME_LIMIT,
        'all_url': _url('home'), 'lost_url': _url('home', type='lost'), 'found_url': _url('home', type='found'),
        'viewall_url': _url('browse', type=kind),
    })


def browse(request):
    q = request.GET.get('q', '').strip()
    kind = _clean_kind(request.GET.get('type'))
    qs = Item.objects.filter(status='open')
    if kind:
        qs = qs.filter(item_type=kind)
    if q:
        qs = _search(qs, q)
    heading = {'lost': 'Lost items', 'found': 'Found items'}.get(kind, 'Browse items')
    return render(request, 'browse.html', {
        'items': qs, 'q': q, 'kind': kind, 'heading': heading,
        'all_url': _url('browse', q=q), 'lost_url': _url('browse', type='lost', q=q),
        'found_url': _url('browse', type='found', q=q),
    })


def item_detail(request, pk):
    item = get_object_or_404(Item.objects.select_related('reported_by'), pk=pk)
    can_manage = request.user.is_authenticated and (request.user.is_staff or item.reported_by_id == request.user.id)
    candidates = Item.objects.filter(status='open', item_type='found' if item.item_type == 'lost' else 'lost').exclude(pk=item.pk).select_related('reported_by')
    matches = match_items(item, candidates) if item.status == 'open' else []
    return render(request, 'item.html', {'item': item, 'can_manage': can_manage, 'matches': matches})


# ---------- logged-in actions ----------
@login_required
def report(request):
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.reported_by = request.user
            item.save()
            messages.success(request, 'Your report was submitted.')
            return redirect('item_detail', pk=item.pk)
    else:
        kind = _clean_kind(request.GET.get('type')) or 'lost'
        form = ItemForm(initial={'item_type': kind, 'date_event': date.today()})
    return render(request, 'report.html', {'form': form})


@login_required
def item_edit(request, pk):
    item = _manageable_item(request, pk)
    form = ItemForm(request.POST or None, request.FILES or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Report updated.')
        return redirect('item_detail', pk=item.pk)
    return render(request, 'report.html', {'form': form, 'editing': True, 'item': item})


@login_required
@require_POST
def item_status(request, pk):
    item = _manageable_item(request, pk)
    new = request.POST.get('status')
    if new in ('open', 'resolved'):
        item.status = new
        item.save(update_fields=['status'])
        messages.success(request, 'Marked as resolved.' if new == 'resolved' else 'Report reopened.')
    return _back(request)


@login_required
@require_POST
def item_delete(request, pk):
    item = _manageable_item(request, pk)
    item.delete()
    messages.success(request, 'Report deleted.')
    return _back(request, never_prefix=reverse('item_detail', args=[pk]))


@login_required
def dashboard(request):
    """Student dashboard: everything this student has reported."""
    if request.user.is_staff:
        return redirect('admin_panel')
    mine = Item.objects.filter(reported_by=request.user)
    stats = mine.aggregate(
        total=Count('id'),
        lost=Count('id', filter=Q(item_type='lost')),
        found=Count('id', filter=Q(item_type='found')),
        resolved=Count('id', filter=Q(status='resolved')),
    )
    return render(request, 'dashboard.html', {'items': mine, 'stats': stats, 'next_url': request.get_full_path()})


@staff_required
def admin_panel(request):
    """Admin dashboard in the site's own design (Django's /admin/ stays as the advanced tool)."""
    q = request.GET.get('q', '').strip()
    kind = _clean_kind(request.GET.get('type'))
    status = request.GET.get('status')
    if status not in ('open', 'resolved'):
        status = None

    qs = Item.objects.select_related('reported_by', 'reported_by__profile')
    if kind:
        qs = qs.filter(item_type=kind)
    if status:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(location__icontains=q) |
                       Q(reported_by__first_name__icontains=q) | Q(reported_by__email__icontains=q) |
                       Q(reported_by__profile__usn__icontains=q))

    stats = Item.objects.aggregate(
        total=Count('id'),
        lost=Count('id', filter=Q(item_type='lost')),
        found=Count('id', filter=Q(item_type='found')),
        open=Count('id', filter=Q(status='open')),
        resolved=Count('id', filter=Q(status='resolved')),
    )
    stats['students'] = User.objects.filter(is_staff=False).count()
    return render(request, 'panel.html', {
        'items': qs[:200], 'stats': stats, 'q': q, 'kind': kind, 'status': status,
        'next_url': request.get_full_path(),
    })


# ---------- login / register ----------
class CustomLoginView(LoginView):
    template_name = 'login.html'
    authentication_form = EmailLoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        nxt = self.get_redirect_url()
        if self.request.user.is_staff:                    # admins -> admin panel (or /admin/ if they asked for it)
            return nxt if nxt.startswith('/admin/') else reverse('admin_panel')
        if nxt.startswith('/admin/'):                     # students can never use /admin/
            nxt = ''
        return nxt or reverse('dashboard')                # students -> where they were heading, else dashboard

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.setdefault('rform', RegisterForm())
        ctx['active_tab'] = 'register' if self.request.GET.get('tab') == 'register' else 'login'
        return ctx


def register(request):
    if request.method != 'POST':
        return redirect(reverse('login') + '?tab=register')
    nxt = request.POST.get('next', '')
    rform = RegisterForm(request.POST)
    if rform.is_valid():
        user = rform.save()
        auth_login(request, user)
        safe = url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()},
                                               require_https=request.is_secure())
        return redirect(nxt if nxt and safe else 'dashboard')
    return render(request, 'login.html', {'form': EmailLoginForm(), 'rform': rform,
                                          'active_tab': 'register', 'next': nxt})

