from django.urls import path

from .views import (
    book_list,
    book_create,
    book_update,
    book_delete,
    register_user,
    login_user,
    logout_user,
    profile,
    add_to_cart,
    remove_from_cart,
    clear_cart,
    cart_page,
    create_order,
    orders_page,
    session_cookie_info,
    clear_session_cookie,
    security_info,
    ajax_check_login,
)

urlpatterns = [
    path('', book_list, name='book_list'),

    path('add/', book_create, name='book_add'),
    path('edit/<int:pk>/', book_update, name='book_edit'),
    path('delete/<int:pk>/', book_delete, name='book_delete'),

    path('register/', register_user, name='register'),
    path('login/', login_user, name='login'),
    path('logout/', logout_user, name='logout'),
    path('profile/', profile, name='profile'),

    path('cart/add/<int:book_id>/', add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:book_id>/', remove_from_cart, name='remove_from_cart'),
    path('cart/clear/', clear_cart, name='clear_cart'),
    path('cart/', cart_page, name='cart'),
    path('cart/order/', create_order, name='create_order'),
    path('orders/', orders_page, name='orders'),

    path('session-cookie/', session_cookie_info, name='session_cookie_info'),
    path('clear-session-cookie/', clear_session_cookie, name='clear_session_cookie'),

    path('security/', security_info, name='security_info'),

    path('ajax/check-login/', ajax_check_login, name='ajax_check_login'),
]