from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib import messages
from .models import Product, Order ,Cart, CartItem, Profile, OrderItem

# Create your views here.
def home(request):
    products = Product.objects.all()
    return render(request, 'home.html' , {'products': products})

def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        password_confirm = request.POST['password_confirm']

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect('register')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return redirect('register')

        User.objects.create(
            username=username,
            email=email,
            password=make_password(password)
        )

        messages.success(request, "Registration successful. Please login.")
        return redirect('login')

    return render(request, 'register.html')

def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            messages.success(request, "Login successful")
            return redirect('products_index')
        else:
            messages.error(request, "Invalid credentials")
            return redirect('login')

    return render(request, 'login.html')

def user_logout(request):
    logout(request)
    messages.success(request, "Logged out successfully")
    return redirect('login')

@login_required(login_url='login')
def products_index(request):
    products = Product.objects.all()
    return render(request, 'products_index.html', {'products': products})

@login_required(login_url='login')
def dashboard(request):
    orders = Order.objects.filter(user=request.user).order_by('-order_date')
    return render(request, 'dashboard.html', {'orders': orders})

@login_required(login_url='login')
def add_to_cart(request, product_id):
    product = Product.objects.get(id=product_id)

    cart = request.session.get('cart', {})

    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] += 1
    else:
        cart[str(product_id)] = {
            'name': product.name,
            'price': float(product.price),
            'quantity': 1
        }

    request.session['cart'] = cart
    messages.success(request, "Product added to cart")
    return redirect('products_index')

@login_required(login_url='login')
def view_cart(request):
    cart = request.session.get('cart', {})
    total = sum(item['price'] * item['quantity'] for item in cart.values())
    return render(request, 'cart.html', {'cart': cart, 'total': total})


@login_required(login_url='login')
def remove_from_cart(request, product_id):
    cart = request.session.get('cart', {})
    cart.pop(str(product_id), None)
    request.session['cart'] = cart
    messages.success(request, "Item removed")
    return redirect('view_cart')


from django.shortcuts import get_object_or_404

@login_required(login_url='login')
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart, created = Cart.objects.get_or_create(user=request.user)

    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    messages.success(request, f"{product.name} added to cart")
    return redirect('products_index')


@login_required(login_url='login')
def view_cart(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    items = cart.cartitem_set.all()
    total = cart.get_total()
    return render(request, 'cart.html', {'cart_items': items, 'total': total})


@login_required(login_url='login')
def update_cart(request, product_id):
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        cart = get_object_or_404(Cart, user=request.user)
        cart_item = get_object_or_404(CartItem, cart=cart, product_id=product_id)
        if quantity > 0:
            cart_item.quantity = quantity
            cart_item.save()
        else:
            cart_item.delete()
    return redirect('view_cart')


@login_required(login_url='login')
def remove_from_cart(request, product_id):
    cart = get_object_or_404(Cart, user=request.user)
    cart_item = get_object_or_404(CartItem, cart=cart, product_id=product_id)
    cart_item.delete()
    messages.success(request, "Item removed from cart")
    return redirect('view_cart')



@login_required(login_url='login')
def update_profile(request):
    
    profile, created = Profile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        profile.phone_number = request.POST.get('phone_number')
        profile.address = request.POST.get('address')
        profile.save()
        messages.success(request, "Your profile has been updated.")
        return redirect('dashboard')
    
    return render(request, 'update_profile.html', {'profile': profile})


@login_required(login_url='login')
def checkout(request):
    
    cart = get_object_or_404(Cart, user=request.user)
    items = cart.cartitem_set.all()
    
    if not items:
        messages.error(request, "Your cart is empty.")
        return redirect('view_cart')


    order = Order.objects.create(user=request.user, total_price=cart.get_total())
    
    for item in items:
        OrderItem.objects.create(
            order=order,
            product=item.product,
            quantity=item.quantity
        )
        item.product.stock -= item.quantity
        item.product.save()

    items.delete()
    messages.success(request, "Order placed successfully!")
    return redirect('dashboard')