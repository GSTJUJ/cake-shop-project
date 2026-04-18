from django import forms
from django.contrib.auth import authenticate
from .models import *


class UserSignInForm(forms.Form):
    user_email = forms.EmailField(
        label='Электронная почта',
        widget=forms.EmailInput(attrs={'placeholder': 'example@mail.com', 'class': 'form-control'})
    )
    user_pass = forms.CharField(
        label='Код доступа',
        widget=forms.PasswordInput(attrs={'placeholder': '********', 'class': 'form-control'})
    )

    def clean(self):
        data = super().clean()
        login = data.get('user_email')
        secret = data.get('user_pass')

        if login and secret:
            auth_user = authenticate(username=login, password=secret)
            if auth_user is None:
                raise forms.ValidationError('Указаны неверные данные для входа')
            self.user_cache = auth_user
            
        return data



class UserRegistrationForm(forms.ModelForm):
    pwd = forms.CharField(
        label='Новый пароль',
        widget=forms.PasswordInput(attrs={'placeholder': 'Придумайте пароль', 'class': 'form-control'})
    )
    pwd_confirm = forms.CharField(
        label='Повтор пароля',
        widget=forms.PasswordInput(attrs={'placeholder': 'Минимум 8 символов', 'class': 'form-control'})
    )

    class Meta:
        model = User
        fields = ('full_name', 'email')
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ваше имя'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@example.com'}),
        }

    def clean_pwd_confirm(self):
        p1 = self.cleaned_data.get('pwd')
        p2 = self.cleaned_data.get('pwd_confirm')
        
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Введенные пароли различаются')
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['pwd'])
        if commit:
            user.save()
        return user



class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['article', 'name', 'unit', 'price', 'bakery', 'cake_type', 'category',
                  'discount', 'stock', 'description', 'photo', 'is_active']
        widgets = {
            'article': forms.TextInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'unit': forms.TextInput(attrs={'class': 'form-control'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'bakery': forms.TextInput(attrs={'class': 'form-control'}),
            'cake_type': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.TextInput(attrs={'class': 'form-control'}),
            'discount': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '100'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'photo': forms.FileInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'article': 'Артикул',
            'name': 'Наименование',
            'unit': 'Единица измерения',
            'price': 'Цена (руб.)',
            'bakery': 'Кондитерская / Бренд',
            'cake_type': 'Тип торта',
            'category': 'Категория',
            'discount': 'Скидка (%)',
            'stock': 'Кол-во на складе',
            'description': 'Описание',
            'photo': 'Фото',
            'is_active': 'Активен',
        }


OrderItemFormSet = forms.inlineformset_factory(
    Order, OrderItem,
    fields=['product', 'quantity'],
    extra=1,
    can_delete=True,
    widgets={
        'product': forms.Select(attrs={'class': 'form-control'}),
        'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
    },
    labels={
        'product': 'Товар',
        'quantity': 'Количество',
    }
)


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['number', 'customer_name', 'customer', 'order_date', 'delivery_date',
                  'delivery_point', 'receipt_code', 'status']
        widgets = {
            'number': forms.NumberInput(attrs={'class': 'form-control'}),
            'customer_name': forms.TextInput(attrs={'class': 'form-control'}),
            'customer': forms.Select(attrs={'class': 'form-control'}),
            'order_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'delivery_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'delivery_point': forms.Select(attrs={'class': 'form-control'}),
            'receipt_code': forms.NumberInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'number': 'Номер заказа',
            'customer_name': 'ФИО клиента',
            'customer': 'Клиент (аккаунт)',
            'order_date': 'Дата заказа',
            'delivery_date': 'Дата доставки',
            'delivery_point': 'Пункт выдачи',
            'receipt_code': 'Код для получения',
            'status': 'Статус',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].required = False
        self.fields['customer'].queryset = User.objects.filter(role=User.ROLE_CLIENT)


class OrderStatusForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'status': 'Статус заказа',
        }


class UserForm(forms.ModelForm):
    password = forms.CharField(
        label='Новый пароль',
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Оставьте пустым, чтобы не менять'})
    )

    class Meta:
        model = User
        fields = ['full_name', 'email', 'access_type', 'is_active']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'full_name': 'ФИО',
            'email': 'Email',
            'role': 'Роль',
            'is_active': 'Активен',
        }
