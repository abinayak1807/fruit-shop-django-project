from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
import razorpay

from .models import Product
from .forms import SignUpForm


# 🏠 Home Page (Search + Filter + Sort)
def home(request):
    products = Product.objects.all()

    # Get filters from GET parameters
    query = request.GET.get('q')
    category = request.GET.get('category', 'All')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    sort_by = request.GET.get('sort_by')

    # Apply filters
    if query:
        products = products.filter(name__icontains=query)
    if category and category != 'All':
        products = products.filter(category=category)
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)

    # Sorting
    if sort_by == 'low_to_high':
        products = products.order_by('price')
    elif sort_by == 'high_to_low':
        products = products.order_by('-price')

    categories = Product.objects.values_list('category', flat=True).distinct()

    context = {
        'products': products,
        'categories': categories,
        'selected_category': category,
        'query': query,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by,
    }
    return render(request, 'shop/home.html', context)


# 🧾 Signup
def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'shop/signup.html', {'form': form})


# 🔐 Login
def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'shop/login.html')


# 🚪 Logout
def logout_view(request):
    logout(request)
    return redirect('home')


# 🛒 Add to Cart
def add_to_cart(request, product_id):
    if not request.user.is_authenticated:
        messages.info(request, "Please log in to add items to your cart.")
        return redirect('login')

    cart = request.session.get('cart', {})
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    request.session['cart'] = cart
    return redirect('cart')


# 🧺 View Cart
def cart_view(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total = 0

    for product_id, quantity in cart.items():
        product = get_object_or_404(Product, id=product_id)
        subtotal = product.price * quantity
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal,
        })
        total += subtotal

    context = {'cart_items': cart_items, 'total': total}
    return render(request, 'shop/cart.html', context)


# ❌ Remove from Cart
def remove_from_cart(request, product_id):
    cart = request.session.get('cart', {})
    if str(product_id) in cart:
        del cart[str(product_id)]
        request.session['cart'] = cart
    return redirect('cart')


# 💳 Checkout (with Razorpay)
def checkout(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total = 0

    # Calculate total
    for product_id, quantity in cart.items():
        product = get_object_or_404(Product, id=product_id)
        subtotal = product.price * quantity
        cart_items.append({'product': product, 'quantity': quantity, 'subtotal': subtotal})
        total += subtotal

    if total == 0:
        messages.warning(request, "Your cart is empty!")
        return redirect('home')

    total_amount_paise = int(total * 100)  # Razorpay uses paise

    # Create Razorpay client and order
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    payment_order = client.order.create({
        "amount": total_amount_paise,
        "currency": "INR",
        "payment_capture": 1
    })

    order_id = payment_order["id"]

    context = {
        "cart_items": cart_items,
        "total": total,
        "razorpay_key": settings.RAZORPAY_KEY_ID,
        "order_id": order_id,
        "amount": total_amount_paise,
    }

    return render(request, "shop/checkout.html", context)


# ✅ Payment success callback (optional)
@csrf_exempt
def payment_success(request):
    if request.method == "POST":
        # You can verify the signature here for security
        request.session['cart'] = {}
        return render(request, "shop/order_success.html")
    return redirect('home')
# ➕ Increase Quantity
def increase_quantity(request, product_id):
    cart = request.session.get('cart', {})
    product_id = str(product_id)

    if product_id in cart:
        cart[product_id] += 1
    else:
        cart[product_id] = 1

    request.session['cart'] = cart
    return redirect('cart')


# ➖ Decrease Quantity
def decrease_quantity(request, product_id):
    cart = request.session.get('cart', {})
    product_id = str(product_id)

    if product_id in cart:
        if cart[product_id] > 1:
            cart[product_id] -= 1
        else:
            del cart[product_id]

    request.session['cart'] = cart
    return redirect('cart')
