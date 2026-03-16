from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.contrib.auth.models import User
import datetime


class Client(models.Model):
    """Клиент туралы ақпарат"""
    
    MARITAL_STATUS_CHOICES = [
        ('single', 'Бойдақ/Тұрмысқа шықпаған'),
        ('married', 'Үйленген/Тұрмыста'),
        ('divorced', 'Ажырасқан'),
        ('widowed', 'Жесір'),
    ]
    
    EDUCATION_CHOICES = [
        ('basic', 'Негізгі'),
        ('secondary', 'Орта'),
        ('vocational', 'Кәсіптік'),
        ('higher', 'Жоғары'),
        ('postgraduate', 'Магистратура/Докторантура'),
    ]
    
    EMPLOYMENT_TYPE_CHOICES = [
        ('employed', 'Жұмыс істейтін'),
        ('self_employed', 'Жеке кәсіпкер'),
        ('unemployed', 'Жұмыссыз'),
        ('retired', 'Зейнеткер'),
        ('student', 'Студент'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, verbose_name='Пайдаланушы')
    first_name = models.CharField(max_length=100, verbose_name='Аты')
    last_name = models.CharField(max_length=100, verbose_name='Тегі')
    middle_name = models.CharField(max_length=100, blank=True, verbose_name='Әкесінің аты')
    iin = models.CharField(max_length=12, unique=True, verbose_name='ЖСН')
    phone = models.CharField(max_length=20, verbose_name='Телефон')
    email = models.EmailField(blank=True, verbose_name='Email')
    
    # Адрес
    city = models.CharField(max_length=100, verbose_name='Қала')
    address = models.TextField(verbose_name='Мекен-жайы')
    
    # Жеке ақпарат
    birth_date = models.DateField(verbose_name='Туған күні')
    marital_status = models.CharField(max_length=20, choices=MARITAL_STATUS_CHOICES, verbose_name='Отбасылық жағдайы')
    education = models.CharField(max_length=20, choices=EDUCATION_CHOICES, verbose_name='Білімі')
    
    # Жұмыс туралы ақпарат
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_TYPE_CHOICES, verbose_name='Жұмыс түрі')
    workplace = models.CharField(max_length=200, blank=True, verbose_name='Жұмыс орны')
    position = models.CharField(max_length=100, blank=True, verbose_name='Лауазымы')
    work_experience_years = models.IntegerField(default=0, validators=[MinValueValidator(0)], verbose_name='Жұмыс өтілі (жыл)')
    monthly_income = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Айлық табысы (теңге)')
    
    # Қосымша ақпарат
    has_property = models.BooleanField(default=False, verbose_name='Жылжымайтын мүлік бар')
    has_vehicle = models.BooleanField(default=False, verbose_name='Көлік құралы бар')
    dependents_count = models.IntegerField(default=0, validators=[MinValueValidator(0)], verbose_name='Бағынушы адамдар саны')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Құрылған уақыты')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Жаңартылған уақыты')
    
    class Meta:
        verbose_name = 'Клиент'
        verbose_name_plural = 'Клиенттер'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.iin})"
    
    @property
    def full_name(self):
        if self.middle_name:
            return f"{self.last_name} {self.first_name} {self.middle_name}"
        return f"{self.last_name} {self.first_name}"
    
    @property
    def age(self):
        today = datetime.date.today()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))


class CreditApplication(models.Model):
    """Несие өтініші"""
    
    CREDIT_TYPE_CHOICES = [
        ('consumer', 'Тұтынушылық несие'),
        ('mortgage', 'Ипотека'),
        ('auto', 'Автокөлік несиесі'),
        ('business', 'Бизнес несиесі'),
        ('education', 'Білім несиесі'),
        ('medical', 'Медициналық несие'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Қаралуда'),
        ('approved', 'Бекітілді'),
        ('rejected', 'Бас тартылды'),
        ('additional_info', 'Қосымша ақпарат қажет'),
    ]
    
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='credit_applications', verbose_name='Клиент')
    credit_type = models.CharField(max_length=20, choices=CREDIT_TYPE_CHOICES, verbose_name='Несие түрі')
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Сомасы (теңге)')
    term_months = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(360)], verbose_name='Мерзімі (ай)')
    purpose = models.TextField(verbose_name='Мақсаты')
    
    # Өтініш мәртебесі
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='Мәртебе')
    
    # Банк қызметкері
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_applications', verbose_name='Қараған қызметкер')
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='Қаралған уақыты')
    notes = models.TextField(blank=True, verbose_name='Ескертпелер')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Құрылған уақыты')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Жаңартылған уақыты')
    
    class Meta:
        verbose_name = 'Несие өтініші'
        verbose_name_plural = 'Несие өтініштері'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"№{self.id} - {self.client.full_name} - {self.amount} теңге"
    
    @property
    def monthly_payment(self):
        """Айлық төлемді есептеу (аннуитеттік схема бойынша)"""
        if self.term_months == 0:
            return 0
        # Жылдық мөлшерлемесі 18% деп есептейік
        annual_rate = 0.18
        monthly_rate = annual_rate / 12
        
        # Аннуитеттік төлем формуласы
        if monthly_rate == 0:
            return self.amount / self.term_months
        
        payment = float(self.amount) * (monthly_rate * (1 + monthly_rate) ** self.term_months) / \
                  ((1 + monthly_rate) ** self.term_months - 1)
        return round(payment, 2)


class PaymentHistory(models.Model):
    """Төлем тарихы"""
    
    PAYMENT_STATUS_CHOICES = [
        ('on_time', 'Уақытында төленді'),
        ('late', 'Кешіктірілді'),
        ('missed', 'Төленбеді'),
        ('partial', 'Ішінара төленді'),
    ]
    
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='payment_history', verbose_name='Клиент')
    creditor_name = models.CharField(max_length=200, verbose_name='Несие беруші')
    credit_type = models.CharField(max_length=100, verbose_name='Несие түрі')
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Сомасы')
    term_months = models.IntegerField(verbose_name='Мерзімі (ай)')
    
    # Төлем ақпараты
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, verbose_name='Төлем мәртебесі')
    delays_count = models.IntegerField(default=0, verbose_name='Кешіктірулер саны')
    max_delay_days = models.IntegerField(default=0, verbose_name='Ең ұзақ кешіктіру (күн)')
    
    start_date = models.DateField(verbose_name='Басталған күні')
    end_date = models.DateField(null=True, blank=True, verbose_name='Аяқталған күні')
    is_active = models.BooleanField(default=False, verbose_name='Белсенді')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Құрылған уақыты')
    
    class Meta:
        verbose_name = 'Төлем тарихы'
        verbose_name_plural = 'Төлем тарихы'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.client.full_name} - {self.creditor_name} - {self.amount} теңге"


class CreditAssessment(models.Model):
    """Несие қабілеттілігін бағалау нәтижесі"""
    
    RISK_LEVEL_CHOICES = [
        ('low', 'Төмен'),
        ('medium', 'Орташа'),
        ('high', 'Жоғары'),
        ('very_high', 'Өте жоғары'),
    ]
    
    DECISION_CHOICES = [
        ('approve', 'Бекіту'),
        ('approve_with_conditions', 'Шартпен бекіту'),
        ('reject', 'Бас тарту'),
        ('manual_review', 'Қолмен қарау'),
    ]
    
    credit_application = models.OneToOneField(CreditApplication, on_delete=models.CASCADE, related_name='assessment', verbose_name='Несие өтініші')
    
    # Ұпайлар
    credit_score = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(1000)], verbose_name='Несие ұпайы')
    risk_level = models.CharField(max_length=20, choices=RISK_LEVEL_CHOICES, verbose_name='Тәуекел деңгейі')
    decision = models.CharField(max_length=30, choices=DECISION_CHOICES, verbose_name='Шешім')
    
    # Ұпайлардың бөлінуі
    income_score = models.IntegerField(default=0, verbose_name='Табыс ұпайы')
    employment_score = models.IntegerField(default=0, verbose_name='Жұмыс ұпайы')
    credit_history_score = models.IntegerField(default=0, verbose_name='Несие тарихы ұпайы')
    property_score = models.IntegerField(default=0, verbose_name='Мүлік ұпайы')
    age_score = models.IntegerField(default=0, verbose_name='Жас ұпайы')
    
    # Талдау
    debt_to_income_ratio = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='Табысқа қатысты қарыз үстемесі')
    max_credit_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Ең жоғары несие сомасы')
    recommended_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='Ұсынылған мөлшерлеме (%)')
    
    # Түсіндірме
    explanation = models.TextField(verbose_name='Түсіндірме')
    recommendations = models.TextField(blank=True, verbose_name='Ұсыныстар')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Құрылған уақыты')
    calculated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Есептеген қызметкер')
    
    class Meta:
        verbose_name = 'Несие бағалауы'
        verbose_name_plural = 'Несие бағалаулары'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Бағалау №{self.id} - Ұпай: {self.credit_score} - {self.get_risk_level_display()}"


class CreditProduct(models.Model):
    """Несие өнімдері"""
    
    CREDIT_TYPE_CHOICES = [
        ('consumer', 'Тұтынушылық несие'),
        ('mortgage', 'Ипотека'),
        ('auto', 'Автокөлік несиесі'),
        ('business', 'Бизнес несиесі'),
        ('education', 'Білім несиесі'),
        ('medical', 'Медициналық несие'),
    ]
    
    name = models.CharField(max_length=200, verbose_name='Атауы')
    credit_type = models.CharField(max_length=20, choices=CREDIT_TYPE_CHOICES, verbose_name='Несие түрі')
    description = models.TextField(verbose_name='Сипаттамасы')
    
    # Шарттары
    min_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Ең төменгі сома')
    max_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Ең жоғары сома')
    min_term = models.IntegerField(verbose_name='Ең төменгі мерзім (ай)')
    max_term = models.IntegerField(verbose_name='Ең жоғары мерзім (ай)')
    base_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='Негізгі мөлшерлеме (%)')
    
    # Талаптар
    min_credit_score = models.IntegerField(default=500, verbose_name='Ең төменгі несие ұпайы')
    min_income = models.DecimalField(max_digits=12, decimal_places=2, default=100000, verbose_name='Ең төменгі табыс')
    
    is_active = models.BooleanField(default=True, verbose_name='Белсенді')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Құрылған уақыты')
    
    class Meta:
        verbose_name = 'Несие өнімі'
        verbose_name_plural = 'Несие өнімдері'
        ordering = ['name']
    
    def __str__(self):
        return self.name
