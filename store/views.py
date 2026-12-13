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
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        postal_code = request.POST.get('postal_code', '').strip()
        payment_method = request.POST.get('payment_method', '')

        if not all([
            full_name, email, address,
            city, postal_code, payment_method
        ]):
            error = 'Please fill in all fields.'

        elif payment_method not in ['COD', 'ONLINE']:
            error = 'Invalid payment method.'

        else:
            try:
                with transaction.atomic():
                    order_items = []
                    total_amount = 0

                    # Check stock and get current product prices
                    for item in cart_items:
                        product = Product.objects.select_for_update().get(
                            id=item['product'].id
                        )

                        quantity = item['quantity']

                        if quantity <= 0:
                            raise ValueError('Invalid product quantity.')

                        if product.stock < quantity:
                            raise ValueError(
                                f'Not enough stock for {product.name}.'
                            )

                        total_amount += product.price * quantity

                        order_items.append({
                            'product': product,
                            'quantity': quantity,
                            'price': product.price
                        })

                    # Create order after stock validation
                    order = Order.objects.create(
                        user=request.user,
                        full_name=full_name,
                        email=email,
                        address=address,
                        city=city,
                        postal_code=postal_code,
                        total_amount=total_amount,
                        payment_method=payment_method
                    )

                    # Create order items and reduce stock
                    for item in order_items:
                        OrderItem.objects.create(
                            order=order,
                            product=item['product'],
                            quantity=item['quantity'],
                            price=item['price']
                        )

                        product = item['product']
                        product.stock -= item['quantity']
                        product.save(update_fields=['stock'])

                # Clear cart after successful order creation
                request.session['cart'] = {}
                request.session.modified = True

                if payment_method == 'ONLINE':
                    return redirect(
                        'process_payment',
                        order_id=order.id
                    )

                return redirect(
                    'order_success',
                    order_id=order.id
                )

            except ValueError as e:
                error = str(e)

        return render(request, 'store/checkout.html', {
            'cart_items': cart_items,
            'total_price': cart.get_total_price(),
            'error': error
        })

    return render(request, 'store/checkout.html', {
        'cart_items': cart_items,
        'total_price': cart.get_total_price()
    })


@login_required
def process_payment(request, order_id):
    if request.method == 'POST':
        result = request.POST.get('payment_result')

        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                id=order_id,
                user=request.user
            )

            # Only online payments are allowed here
            if order.payment_method != 'ONLINE':
                return redirect('order_success', order_id=order.id)

            # Prevent processing an already completed payment
            if order.payment_status != 'Pending':
                return redirect('order_success', order_id=order.id)

            if result == 'success':
                order.payment_status = 'Paid'

            elif result == 'failed':
                # Restore stock only once
                for item in order.items.select_related('product'):
                    product = item.product
                    product.stock += item.quantity
                    product.save(update_fields=['stock'])

                order.payment_status = 'Failed'

            else:
                return render(request, 'store/payment.html', {
                    'order': order,
                    'error': 'Invalid payment result.'
                })

            order.save(update_fields=['payment_status'])

        return redirect('order_success', order_id=order.id)

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    if (
        order.payment_method != 'ONLINE'
        or order.payment_status != 'Pending'
    ):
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
def cancel_order(request, order_id):

    if request.method != 'POST':
        return redirect('my_orders')

    with transaction.atomic():

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            user=request.user
        )

        # Allow cancellation only for COD orders
        if order.payment_method != 'COD':
            return redirect('order_detail', order_id=order.id)

        # Only pending orders can be cancelled
        if (
            order.status != 'Processing'
            or order.payment_status != 'Pending'
        ):
            return redirect('order_detail', order_id=order.id)

        # Restore product stock
        for item in order.items.select_related('product'):
            product = Product.objects.select_for_update().get(
                id=item.product.id
            )

            product.stock += item.quantity
            product.save(update_fields=['stock'])

        # Update order status
        order.status = 'Cancelled'
        order.save(update_fields=['status'])

    return redirect('my_orders')


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    order_items = order.items.select_related('product').all()

    for item in order_items:
        item.subtotal = item.price * item.quantity

    return render(request, 'store/order_detail.html', {
        'order': order,
        'order_items': order_items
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