from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from .models import Product, Category
from .forms import ProductForm, CategoryForm


@login_required
def product_list(request):
    qs = Product.objects.filter(company=request.user.company, is_active=True).select_related('category')
    q = request.GET.get('q', '')
    cat = request.GET.get('category', '')
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(reference__icontains=q)
    if cat:
        qs = qs.filter(category_id=cat)
    paginator = Paginator(qs.order_by('name'), 20)
    page = paginator.get_page(request.GET.get('page'))
    categories = Category.objects.filter(company=request.user.company)
    return render(request, 'products/product_list.html', {
        'page_obj': page, 'q': q, 'cat': cat, 'categories': categories
    })


@login_required
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, company=request.user.company)
        if form.is_valid():
            p = form.save(commit=False)
            p.company = request.user.company
            p.save()
            messages.success(request, f'Produit "{p.name}" créé.')
            return redirect('products:product_list')
    else:
        form = ProductForm(company=request.user.company)
    return render(request, 'products/product_form.html', {'form': form, 'title': 'Nouveau produit'})


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk, company=request.user.company)
    stocks = product.stocks.select_related('warehouse')
    return render(request, 'products/product_detail.html', {'product': product, 'stocks': stocks})


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk, company=request.user.company)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product, company=request.user.company)
        if form.is_valid():
            form.save()
            messages.success(request, 'Produit modifié.')
            return redirect('products:product_detail', pk=pk)
    else:
        form = ProductForm(instance=product, company=request.user.company)
    return render(request, 'products/product_form.html', {'form': form, 'title': 'Modifier produit'})


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk, company=request.user.company)
    if request.method == 'POST':
        product.is_active = False
        product.save()
        messages.success(request, 'Produit désactivé.')
        return redirect('products:product_list')
    return render(request, 'products/product_confirm_delete.html', {'object': product})


@login_required
def category_list(request):
    categories = Category.objects.filter(company=request.user.company).order_by('name')
    return render(request, 'products/category_list.html', {'categories': categories})


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save(commit=False)
            cat.company = request.user.company
            cat.save()
            messages.success(request, f'Catégorie "{cat.name}" créée.')
            return redirect('products:category_list')
    else:
        form = CategoryForm()
    return render(request, 'products/category_form.html', {'form': form, 'title': 'Nouvelle catégorie'})


@login_required
def category_edit(request, pk):
    cat = get_object_or_404(Category, pk=pk, company=request.user.company)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=cat)
        if form.is_valid():
            form.save()
            messages.success(request, 'Catégorie modifiée.')
            return redirect('products:category_list')
    else:
        form = CategoryForm(instance=cat)
    return render(request, 'products/category_form.html', {'form': form, 'title': 'Modifier catégorie'})


@login_required
def category_delete(request, pk):
    cat = get_object_or_404(Category, pk=pk, company=request.user.company)
    if request.method == 'POST':
        cat.delete()
        messages.success(request, 'Catégorie supprimée.')
        return redirect('products:category_list')
    return render(request, 'products/category_confirm_delete.html', {'object': cat})
