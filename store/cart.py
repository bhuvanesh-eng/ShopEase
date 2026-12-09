class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('cart')

        if not cart:
            cart = self.session['cart'] = {}

        self.cart = cart

    def add(self, product, quantity=1):
        product_id = str(product.id)

        if product_id not in self.cart:
            self.cart[product_id] = {
                'quantity': 0,
                'price': str(product.price)
            }

        self.cart[product_id]['quantity'] += quantity
        self.save()

    def remove(self, product):
        product_id = str(product.id)

        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def update_quantity(self, product, quantity):
        product_id = str(product.id)

        if product_id in self.cart:
            if quantity > 0:
                self.cart[product_id]['quantity'] = quantity
            else:
                del self.cart[product_id]

            self.save()

    def save(self):
        self.session.modified = True

    def get_items(self):
        from .models import Product

        products = Product.objects.filter(
            id__in=self.cart.keys()
        )

        items = []

        for product in products:
            quantity = self.cart[str(product.id)]['quantity']

            items.append({
                'product': product,
                'quantity': quantity,
                'total_price': product.price * quantity
            })

        return items

    def get_total_price(self):
        return sum(
            item['total_price'] for item in self.get_items()
        )