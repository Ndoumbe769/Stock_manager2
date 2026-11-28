from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme
from .models import CustomUser
from .forms import CustomUserCreationForm, CustomUserEditForm, ProfileForm


def login_view(request):
    if request.user.is_authenticated:
        return redirect('companies:dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            next_url = request.GET.get('next', '')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('companies:dashboard')
        messages.error(request, 'Identifiant ou mot de passe incorrect.')
    return render(request, 'accounts/login.html')


def logout_view(request):
    logout(request)
    return redirect('accounts:login')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profil mis à jour avec succès.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'accounts/profile.html', {'form': form})


@login_required
def user_list(request):
    if not request.user.is_admin:
        messages.error(request, 'Accès refusé.')
        return redirect('companies:dashboard')
    users = CustomUser.objects.filter(company=request.user.company).order_by('username')
    return render(request, 'accounts/user_list.html', {'users': users})


@login_required
def user_create(request):
    if not request.user.is_admin:
        messages.error(request, 'Accès refusé.')
        return redirect('companies:dashboard')
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.company = request.user.company
            user.save()
            messages.success(request, f'Utilisateur {user.username} créé avec succès.')
            return redirect('accounts:user_list')
    else:
        form = CustomUserCreationForm()
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Nouvel utilisateur'})


@login_required
def user_edit(request, pk):
    if not request.user.is_admin:
        messages.error(request, 'Accès refusé.')
        return redirect('companies:dashboard')
    user = get_object_or_404(CustomUser, pk=pk, company=request.user.company)
    if request.method == 'POST':
        form = CustomUserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Utilisateur modifié avec succès.')
            return redirect('accounts:user_list')
    else:
        form = CustomUserEditForm(instance=user)
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Modifier utilisateur'})


@login_required
def user_delete(request, pk):
    if not request.user.is_admin:
        messages.error(request, 'Accès refusé.')
        return redirect('companies:dashboard')
    user = get_object_or_404(CustomUser, pk=pk, company=request.user.company)
    if request.method == 'POST':
        user.delete()
        messages.success(request, 'Utilisateur supprimé.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_confirm_delete.html', {'object': user})
