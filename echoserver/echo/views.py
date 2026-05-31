from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.hashers import check_password, make_password
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import BookForm, LoginForm, RegisterForm

try:
    from .forms import ProfileForm
except ImportError:
    ProfileForm = None

from .models import AppUser, Book

try:
    from .models import Order, OrderItem
except ImportError:
    Order = None
    OrderItem = None


def get_current_user(request):
    user_id = request.session.get('user_id')
    if user_id:
        return AppUser.objects.filter(id=user_id).first()
    return None


def is_admin(request):
    user = get_current_user(request)
    return user is not None and user.role == 'admin'


def get_cart(request):
    return request.session.get('cart', {})


def save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True


def get_cart_count(request):
    cart = get_cart(request)
    return sum(cart.values())


def book_list(request):
    visits = request.session.get('visits', 0) + 1
    request.session['visits'] = visits

    last_visit = request.COOKIES.get('last_visit', 'Первое посещение')

    search_query = request.GET.get('q', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()

    books = Book.objects.all().order_by('id')

    if search_query:
        books = books.filter(
            Q(title__icontains=search_query) |
            Q(author__icontains=search_query)
        )

    if min_price:
        try:
            books = books.filter(price__gte=Decimal(min_price.replace(',', '.')))
        except Exception:
            pass

    if max_price:
        try:
            books = books.filter(price__lte=Decimal(max_price.replace(',', '.')))
        except Exception:
            pass

    paginator = Paginator(books, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    current_user = get_current_user(request)
    cart_count = get_cart_count(request)

    context = {
        'page_obj': page_obj,
        'current_user': current_user,
        'is_admin': is_admin(request),
        'cart_count': cart_count,
        'visits': visits,
        'last_visit': last_visit,
        'search_query': search_query,
        'min_price': min_price,
        'max_price': max_price,
    }

    response = render(request, 'echo/book_list.html', context)
    response.set_cookie(
        'last_visit',
        timezone.now().strftime('%d.%m.%Y %H:%M:%S'),
        max_age=60 * 60 * 24 * 30
    )
    return response


def book_create(request):
    current_user = get_current_user(request)

    if current_user is None:
        return redirect('login')

    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('book_list')
    else:
        form = BookForm()

    return render(request, 'echo/book_form.html', {
        'form': form,
        'title': 'Добавить книгу'
    })


def book_update(request, pk):
    if not is_admin(request):
        return redirect('book_list')

    book = get_object_or_404(Book, pk=pk)

    if request.method == 'POST':
        form = BookForm(request.POST, instance=book)
        if form.is_valid():
            form.save()
            return redirect('book_list')
    else:
        form = BookForm(instance=book)

    return render(request, 'echo/book_form.html', {
        'form': form,
        'title': 'Изменить книгу'
    })


def book_delete(request, pk):
    if not is_admin(request):
        return redirect('book_list')

    book = get_object_or_404(Book, pk=pk)

    if request.method == 'POST':
        book.delete()
        return redirect('book_list')

    return render(request, 'echo/book_confirm_delete.html', {
        'book': book
    })


def register_user(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.password = make_password(user.password)
            user.role = 'user'
            user.save()

            messages.success(request, 'Регистрация выполнена успешно')
            return redirect('login')
    else:
        form = RegisterForm()

    return render(request, 'echo/register.html', {
        'form': form
    })


def login_user(request):
    error = ''

    if request.method == 'POST':
        form = LoginForm(request.POST)

        if form.is_valid():
            login = form.cleaned_data['login']
            password = form.cleaned_data['password']

            user = AppUser.objects.filter(login=login).first()

            if user and check_password(password, user.password):
                request.session['user_id'] = user.id
                return redirect('book_list')
            else:
                error = 'Неверный логин или пароль'
    else:
        form = LoginForm()

    return render(request, 'echo/login.html', {
        'form': form,
        'error': error
    })


def logout_user(request):
    request.session.flush()
    return redirect('book_list')


def profile(request):
    current_user = get_current_user(request)

    if current_user is None:
        return redirect('login')

    if ProfileForm is None:
        return redirect('book_list')

    if request.method == 'POST':
        try:
            form = ProfileForm(request.POST, instance=current_user, current_user=current_user)
        except TypeError:
            form = ProfileForm(request.POST, instance=current_user)

        if form.is_valid():
            user = form.save(commit=False)

            new_password = form.cleaned_data.get('new_password')
            if new_password:
                user.password = make_password(new_password)

            user.save()
            messages.success(request, 'Данные пользователя обновлены')
            return redirect('profile')
    else:
        try:
            form = ProfileForm(instance=current_user, current_user=current_user)
        except TypeError:
            form = ProfileForm(instance=current_user)

    return render(request, 'echo/profile.html', {
        'form': form,
        'current_user': current_user
    })


def add_to_cart(request, book_id):
    current_user = get_current_user(request)

    if current_user is None:
        return redirect('login')

    get_object_or_404(Book, id=book_id)

    cart = get_cart(request)
    book_id_str = str(book_id)
    cart[book_id_str] = cart.get(book_id_str, 0) + 1

    save_cart(request, cart)
    return redirect('book_list')


def remove_from_cart(request, book_id):
    cart = get_cart(request)
    book_id_str = str(book_id)

    if book_id_str in cart:
        del cart[book_id_str]

    save_cart(request, cart)
    return redirect('cart')


def clear_cart(request):
    save_cart(request, {})
    return redirect('cart')


def cart_page(request):
    current_user = get_current_user(request)

    if current_user is None:
        return redirect('login')

    cart = get_cart(request)
    cart_items = []
    total_price = Decimal('0')

    for book_id, quantity in cart.items():
        book = Book.objects.filter(id=book_id).first()
        if book:
            item_total = book.price * quantity
            total_price += item_total

            cart_items.append({
                'book': book,
                'quantity': quantity,
                'item_total': item_total
            })

    return render(request, 'echo/cart.html', {
        'cart_items': cart_items,
        'total_price': total_price,
        'current_user': current_user
    })


def create_order(request):
    current_user = get_current_user(request)

    if current_user is None:
        return redirect('login')

    if Order is None or OrderItem is None:
        return redirect('cart')

    cart = get_cart(request)

    if not cart:
        return redirect('cart')

    total_price = Decimal('0')

    for book_id, quantity in cart.items():
        book = Book.objects.filter(id=book_id).first()
        if book:
            total_price += book.price * quantity

    order_fields = {field.name for field in Order._meta.fields}
    order_data = {}

    if 'user' in order_fields:
        order_data['user'] = current_user
    if 'total_price' in order_fields:
        order_data['total_price'] = total_price
    if 'total' in order_fields:
        order_data['total'] = total_price

    order = Order.objects.create(**order_data)

    item_fields = {field.name for field in OrderItem._meta.fields}

    for book_id, quantity in cart.items():
        book = Book.objects.filter(id=book_id).first()

        if book:
            item_data = {}

            if 'order' in item_fields:
                item_data['order'] = order
            if 'book' in item_fields:
                item_data['book'] = book
            if 'quantity' in item_fields:
                item_data['quantity'] = quantity
            if 'price' in item_fields:
                item_data['price'] = book.price
            if 'book_title' in item_fields:
                item_data['book_title'] = book.title
            if 'book_author' in item_fields:
                item_data['book_author'] = book.author
            if 'item_total' in item_fields:
                item_data['item_total'] = book.price * quantity

            OrderItem.objects.create(**item_data)

    save_cart(request, {})
    return redirect('orders')


def orders_page(request):
    current_user = get_current_user(request)

    if current_user is None:
        return redirect('login')

    if Order is None:
        orders = []
    else:
        order_fields = {field.name for field in Order._meta.fields}

        if 'user' in order_fields:
            orders = Order.objects.filter(user=current_user).order_by('-id')
        else:
            orders = Order.objects.all().order_by('-id')

    return render(request, 'echo/orders.html', {
        'orders': orders,
        'current_user': current_user
    })


def session_cookie_info(request):
    return render(request, 'echo/session_cookie_info.html', {
        'session_data': dict(request.session.items()),
        'cookies_data': request.COOKIES
    })


def clear_session_cookie(request):
    request.session.flush()
    response = redirect('book_list')
    response.delete_cookie('last_visit')
    return response


def security_info(request):
    current_user = get_current_user(request)

    return render(request, 'echo/security_info.html', {
        'current_user': current_user
    })


def ajax_check_login(request):
    login = request.GET.get('login', '').strip()

    if not login:
        return JsonResponse({
            'available': False,
            'message': 'Введите логин.'
        })

    if not login.replace('_', '').isalnum():
        return JsonResponse({
            'available': False,
            'message': 'Логин может содержать только латинские буквы, цифры и знак подчеркивания.'
        })

    if AppUser.objects.filter(login=login).exists():
        return JsonResponse({
            'available': False,
            'message': 'Такой логин уже занят.'
        })

    return JsonResponse({
        'available': True,
        'message': 'Логин свободен.'
    })