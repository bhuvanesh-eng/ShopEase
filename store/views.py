from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction
from .models import Product, Order, OrderItem
from .cart import Cart


def home(request):
    search_query = request.GET.get('q', '')
    selected_category = request.GET.get('category', '')

    products = Product.objects.all()

    if search_query:
        products = products.filter(name__icontains=search_query)

    if selected_category:
        products = products.filter(category__iexact=selected_category)

    categories = Product.objects.values_list(
        'category', flat=True
    ).distinct()

    return render(request, 'store/home.html', {
        'products': products,
        'search_query': search_query,
        'categories': categories,
        'selected_category': selected_category
    })

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    return render(request, 'store/product_detail.html', {
        'product': product
    })
    
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    cart = Cart(request)
    cart.add(product)

    return redirect('cart')


def cart_view(request):
    cart = Cart(request)

    return render(request, 'store/cart.html', {
        'cart_items': cart.get_items(),
        'total_price': cart.get_total_price()
    })


def remove_from_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    cart = Cart(request)
    cart.remove(product)

    return redirect('cart')

def update_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    cart = Cart(request)

    quantity = int(request.POST.get('quantity', 1))

    cart.update_quantity(product, quantity)

    return redirect('cart')

@login_required
def checkout(request):
    cart = Cart(request)
    cart_items = cart.get_items()

    if not cart_items:
        return redirect('cart')

    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        address = request.POST.get('address')
        city = request.POST.get('city')
        postal_code = request.POST.get('postal_code')
        payment_method = request.POST.get('payment_method')

        if not all([full_name, email, address, city, postal_code,payment_method]):
            return render(request, 'store/checkout.html', {
                'cart_items': cart_items,
                'total_price': cart.get_total_price(),
                'error': 'Please fill in all fields.'
            })

        with transaction.atomic():
            order = Order.objects.create(
                user=request.user,
                full_name=full_name,
                email=email,
                address=address,
                city=city,
                postal_code=postal_code,
                total_amount=cart.get_total_price(),
                payment_method=payment_method
            )

            for item in cart_items:
                product = Product.objects.select_for_update().get(
                    id=item['product'].id
                )

                if product.stock < item['quantity']:
                    raise ValueError(
                        f'Not enough stock for {product.name}.'
                    )

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=item['quantity'],
                    price=product.price
                )

                product.stock -= item['quantity']
                product.save()

        request.session['cart'] = {}

        if payment_method == 'ONLINE':
             return redirect('process_payment', order_id=order.id)

        return redirect('order_success', order_id=order.id)

    return render(request, 'store/checkout.html', {
        'cart_items': cart_items,
        'total_price': cart.get_total_price()
    })

@login_required
def process_payment(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    if request.method == 'POST':
        result = request.POST.get('payment_result')

        if result == 'success':
            order.payment_status = 'Paid'

        elif result == 'failed':
            order.payment_status = 'Failed'

            for item in order.items.all():
                product = item.product
                product.stock += item.quantity
                product.save()

        order.save()

        return redirect('order_success', order_id=order.id)

    return render(request, 'store/payment.html', {
        'order': order
    })

@login_required
def order_success(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(request, 'store/order_success.html', {
        'order': order
    })
@login_required
def my_orders(request):
    orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'store/my_orders.html', {
        'orders': orders
    })

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(request, 'store/order_detail.html', {
        'order': order
    })
    
def register(request):

    if request.method == 'POST':

        form = UserCreationForm(request.POST)

        if form.is_valid():

            user = form.save()

            login(request, user)

            return redirect('home')

    else:

        form = UserCreationForm()

    return render(request, 'store/register.html', {
        'form': form
    })