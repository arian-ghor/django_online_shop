from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from orders.models import Order

from .forms import ProfileForm


@login_required
def dashboard_view(request):
    orders = list(
        Order.objects.filter(user=request.user)
        .prefetch_related('items__product')
        .order_by('-datetime_created')
    )
    paid_orders = [order for order in orders if order.is_paid]
    context = {
        'recent_orders': orders[:5],
        'orders_count': len(orders),
        'paid_count': len(paid_orders),
        'pending_count': len(orders) - len(paid_orders),
        'total_spent': sum(order.get_total_price() for order in paid_orders),
    }
    return render(request, 'account/dashboard.html', context)


@login_required
def profile_view(request):
    form = ProfileForm(instance=request.user)
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'اطلاعات حساب با موفقیت به‌روزرسانی شد.')
            return redirect('user_profile')
    return render(request, 'account/profile.html', {'form': form})
