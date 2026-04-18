from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from functools import wraps
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.db.models import Q

from .models import *
from .forms import *

def role_required(*allowed_roles):
    def actual_decorator(func):
        @wraps(func)
        def inner(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            current_role = getattr(request.user, 'role', None)
            if current_role not in allowed_roles:
                messages.warning(request, 'У вас нет разрешения на просмотр этой страницы')
                return redirect('catalog')
            
            return func(request, *args, **kwargs)
        return inner
    return actual_decorator



def login_view(request):
    if request.user.is_authenticated:
        return redirect('catalog')
    form = UserSignInForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.user)
        return redirect(request.GET.get('next', 'catalog'))
    return render(request, 'shop/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('catalog')

    registration_form = UserRegistrationForm(data=request.POST or None)

    if request.method == 'POST':
        if registration_form.is_valid():
            new_user = registration_form.save(commit=False)
            
            new_user.role = User.CLIENT_LEVEL
            raw_password = registration_form.cleaned_data.get('pwd')
            new_user.set_password(raw_password)
            
            new_user.save()
            
            login(request, new_user)
            messages.info(request, f'Регистрация завершена. Рады вас видеть, {new_user.full_name}!')
            return redirect('catalog')

    context = {'form': registration_form}
    return render(request, 'shop/register.html', context)



def catalog_view(request):
    products = Product.objects.filter(is_active=True)
    is_auth = request.user.is_authenticated

    if is_auth:
        search = request.GET.get('search', '').strip()
        category = request.GET.get('category', '')
        cake_type = request.GET.get('cake_type', '')
        bakery = request.GET.get('bakery', '')
        price_min = request.GET.get('price_min', '')
        price_max = request.GET.get('price_max', '')
        sort = request.GET.get('sort', '')

        if search:
            products = products.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )
        if category:
            products = products.filter(category__icontains=category)
        if cake_type:
            products = products.filter(cake_type__icontains=cake_type)
        if bakery:
            products = products.filter(bakery__icontains=bakery)
        if price_min:
            try:
                products = products.filter(price__gte=float(price_min))
            except ValueError:
                pass
        if price_max:
            try:
                products = products.filter(price__lte=float(price_max))
            except ValueError:
                pass

        sort_map = {
            'price_asc': 'price',
            'price_desc': '-price',
            'name_asc': 'name',
            'name_desc': '-name',
            'discount_desc': '-discount',
        }
        if sort in sort_map:
            products = products.order_by(sort_map[sort])

        all_products = Product.objects.filter(is_active=True)
        categories = sorted(set(all_products.values_list('category', flat=True)))
        cake_types = sorted(set(all_products.values_list('cake_type', flat=True)))
        bakeries = sorted(set(all_products.values_list('bakery', flat=True)))
    else:
        search = category = cake_type = bakery = price_min = price_max = sort = ''
        categories = cake_types = bakeries = []

    paginator = Paginator(products, 12)
    page = request.GET.get('page', 1)
    products_page = paginator.get_page(page)

    return render(request, 'shop/catalog.html', {
        'products': products_page,
        'is_auth': is_auth,
        'search': search,
        'category': category,
        'cake_type': cake_type,
        'bakery': bakery,
        'price_min': price_min,
        'price_max': price_max,
        'sort': sort,
        'categories': categories,
        'cake_types': cake_types,
        'bakeries': bakeries,
    })


def product_detail_view(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    return render(request, 'shop/product_detail.html', {'product': product})


@login_required
def orders_view(request):
    current_user = request.user
    queryset = Order.objects.select_related('delivery_point', 'customer').prefetch_related('items__product')

    if current_user.role == User.CLIENT_LEVEL:
        queryset = queryset.filter(customer=current_user)
        
    elif current_user.role in {User.STAFF_LEVEL, User.SUPERUSER_LEVEL}:
        query_params = request.GET
        search_query = query_params.get('search', '').strip()
        status_val = query_params.get('status')
        start_date = query_params.get('date_from')
        end_date = query_params.get('date_to')
        ordering = query_params.get('sort', '-order_date')

        if search_query:
            queryset = queryset.filter(
                Q(customer_name__icontains=search_query) | 
                Q(number__icontains=search_query)
            )
        
        filters = {}
        if status_val:
            filters['status'] = status_val
        if start_date:
            filters['order_date__gte'] = start_date
        if end_date:
            filters['order_date__lte'] = end_date
            
        queryset = queryset.filter(**filters)

        valid_sorts = {'order_date', '-order_date', 'number', '-number'}
        if ordering in valid_sorts:
            queryset = queryset.order_by(ordering)
    else:
        queryset = queryset.none()

    items_per_page = 15
    paginator = Paginator(queryset, items_per_page)
    current_page = paginator.get_page(request.GET.get('page', 1))

    context = {
        'orders': current_page,
        'status_list': Order.STATUS_CHOICES,
        'filters': {
            'search': request.GET.get('search', ''),
            'status': request.GET.get('status', ''),
            'from': request.GET.get('date_from', ''),
            'to': request.GET.get('date_to', ''),
            'active_sort': request.GET.get('sort', '-order_date'),
        }
    }

    return render(request, 'shop/orders.html', context)



@login_required
def order_detail_view(request, pk):
    user = request.user
    order = get_object_or_404(Order, pk=pk)

    if user.role == User.CLIENT_LEVEL and order.customer != user:
        messages.error(request, 'Нет доступа к этому заказу')
        return redirect('orders')

    status_form = None
    if user.role in (User.STAFF_LEVEL, User.SUPERUSER_LEVEL):
        status_form = OrderStatusForm(request.POST or None, instance=order)
        if request.method == 'POST' and status_form.is_valid():
            status_form.save()
            messages.success(request, 'Статус заказа обновлён')
            return redirect('order_detail', pk=pk)

    return render(request, 'shop/order_detail.html', {
        'order': order,
        'status_form': status_form,
    })


@role_required(User.SUPERUSER_LEVEL)
def product_create_view(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Товар добавлен')
        return redirect('catalog')
    return render(request, 'shop/product_form.html', {'form': form, 'title': 'Добавить товар'})


@role_required(User.SUPERUSER_LEVEL)
def product_edit_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Товар обновлён')
        return redirect('product_detail', pk=pk)
    return render(request, 'shop/product_form.html', {'form': form, 'title': 'Редактировать товар', 'product': product})


@role_required(User.SUPERUSER_LEVEL)
def product_delete_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.is_active = False
        product.save()
        messages.success(request, 'Товар удалён')
        return redirect('catalog')
    return render(request, 'shop/confirm_delete.html', {
        'object': product,
        'title': f'Удалить товар «{product.name}»?',
        'back_url': 'catalog',
    })


@role_required(User.SUPERUSER_LEVEL)
def order_create_view(request):
    form = OrderForm(request.POST or None)
    formset = OrderItemFormSet(request.POST or None)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        order = form.save()
        formset.instance = order
        formset.save()
        messages.success(request, f'Заказ №{order.number} создан')
        return redirect('order_detail', pk=order.pk)
    return render(request, 'shop/order_form.html', {
        'form': form, 'formset': formset, 'title': 'Создать заказ'
    })


from django.db import transaction

@role_required(User.SUPERUSER_LEVEL)
def modify_order(request, order_id):
    current_order = get_object_or_404(Order, pk=order_id)
    
    main_form = OrderForm(data=request.POST or None, instance=current_order)
    items_set = OrderItemFormSet(data=request.POST or None, instance=current_order)

    if request.method == 'POST':
        if main_form.is_valid() and items_set.is_valid():
            with transaction.atomic():
                main_form.save()
                items_set.save()
            
            messages.success(request, f'Данные по заказу №{current_order.pk} успешно изменены')
            return redirect('order_detail', pk=current_order.pk)

    context = {
        'form': main_form,
        'formset': items_set,
        'page_title': 'Корректировка заказа',
        'object': current_order
    }
    return render(request, 'shop/order_form.html', context)



@role_required(User.SUPERUSER_LEVEL)
def order_delete_view(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        order.delete()
        messages.success(request, 'Заказ удалён')
        return redirect('orders')
    return render(request, 'shop/confirm_delete.html', {
        'object': order,
        'title': f'Удалить заказ №{order.number}?',
        'back_url': 'orders',
    })


@role_required(User.SUPERUSER_LEVEL)
def users_view(request):
    search = request.GET.get('search', '').strip()
    role_filter = request.GET.get('role', '')
    users = User.objects.all().order_by('full_name')

    if search:
        users = users.filter(
            Q(full_name__icontains=search) | Q(email__icontains=search)
        )
    if role_filter:
        users = users.filter(role=role_filter)

    paginator = Paginator(users, 15)
    page = request.GET.get('page', 1)
    users_page = paginator.get_page(page)

    return render(request, 'shop/users.html', {
        'users': users_page,
        'search': search,
        'role_filter': role_filter,
        'role_choices': User.ROLE_CHOICES,
    })


@role_required(User.SUPERUSER_LEVEL)
def user_create_view(request):
    form = UserForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        password = form.cleaned_data.get('password')
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        if user.role == User.SUPERUSER_LEVEL:
            user.is_staff = True
        user.save()
        messages.success(request, f'Пользователь {user.full_name} создан')
        return redirect('users')
    return render(request, 'shop/user_form.html', {'form': form, 'title': 'Добавить пользователя'})


@role_required(User.SUPERUSER_LEVEL)
def user_edit_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    form = UserForm(request.POST or None, instance=user_obj)
    if request.method == 'POST' and form.is_valid():
        user_obj = form.save(commit=False)
        password = form.cleaned_data.get('password')
        if password:
            user_obj.set_password(password)
        user_obj.is_staff = user_obj.role == User.SUPERUSER_LEVEL
        user_obj.save()
        messages.success(request, 'Пользователь обновлён')
        return redirect('users')
    return render(request, 'shop/user_form.html', {
        'form': form, 'title': f'Редактировать: {user_obj.full_name}', 'user_obj': user_obj
    })


@role_required(User.SUPERUSER_LEVEL)
def user_delete_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.user.pk == user_obj.pk:
        messages.error(request, 'Нельзя удалить себя')
        return redirect('users')
    if request.method == 'POST':
        user_obj.delete()
        messages.success(request, 'Пользователь удалён')
        return redirect('users')
    return render(request, 'shop/confirm_delete.html', {
        'object': user_obj,
        'title': f'Удалить пользователя {user_obj.full_name}?',
        'back_url': 'users',
    })
