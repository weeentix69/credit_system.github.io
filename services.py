"""
Несие қабілеттілігін бағалау сервисі
"""
from decimal import Decimal
from .models import CreditAssessment, PaymentHistory


class CreditScoringService:
    """Несие ұпайын есептеу сервисі"""
    
    def __init__(self, credit_application):
        self.application = credit_application
        self.client = credit_application.client
        self.scores = {
            'income': 0,
            'employment': 0,
            'credit_history': 0,
            'property': 0,
            'age': 0,
        }
    
    def calculate_all_scores(self):
        """Барлық ұпайларды есептеу"""
        self.scores['income'] = self._calculate_income_score()
        self.scores['employment'] = self._calculate_employment_score()
        self.scores['credit_history'] = self._calculate_credit_history_score()
        self.scores['property'] = self._calculate_property_score()
        self.scores['age'] = self._calculate_age_score()
        
        total_score = sum(self.scores.values())
        return total_score, self.scores
    
    def _calculate_income_score(self):
        """Табыс бойынша ұпайды есептеу (максимум 250 ұпай)"""
        monthly_income = float(self.client.monthly_income)
        monthly_payment = float(self.application.monthly_payment)
        
        # DTI (Debt-to-Income) есептеу
        if monthly_income > 0:
            dti = (monthly_payment / monthly_income) * 100
        else:
            dti = 100
        
        # DTI неғұрлым төмен болса, соғұрлым жақсы
        if dti <= 20:
            score = 250
        elif dti <= 30:
            score = 200
        elif dti <= 40:
            score = 150
        elif dti <= 50:
            score = 100
        elif dti <= 60:
            score = 50
        else:
            score = 0
        
        # Табыс деңгейі бойынша қосымша ұпай
        if monthly_income >= 1000000:
            score += 0  # Максимумға жеттік
        elif monthly_income >= 500000:
            score = min(score + 0, 250)
        elif monthly_income >= 300000:
            score = min(score - 10, 250)
        elif monthly_income >= 150000:
            score = min(score - 25, 250)
        else:
            score = min(score - 50, 250)
        
        return max(0, min(score, 250))
    
    def _calculate_employment_score(self):
        """Жұмыс бойынша ұпайды есептеу (максимум 200 ұпай)"""
        score = 0
        
        # Жұмыс түрі
        employment_scores = {
            'employed': 80,
            'self_employed': 60,
            'retired': 50,
            'student': 30,
            'unemployed': 0,
        }
        score += employment_scores.get(self.client.employment_type, 0)
        
        # Жұмыс өтілі
        experience = self.client.work_experience_years
        if experience >= 10:
            score += 70
        elif experience >= 5:
            score += 60
        elif experience >= 3:
            score += 45
        elif experience >= 1:
            score += 30
        else:
            score += 10
        
        # Білім
        education_scores = {
            'postgraduate': 50,
            'higher': 40,
            'vocational': 30,
            'secondary': 20,
            'basic': 10,
        }
        score += education_scores.get(self.client.education, 0)
        
        return min(score, 200)
    
    def _calculate_credit_history_score(self):
        """Несие тарихы бойынша ұпайды есептеу (максимум 300 ұпай)"""
        score = 150  # Бастапқы ұпай
        
        # Клиенттің барлық төлем тарихын алу
        payment_history = PaymentHistory.objects.filter(client=self.client)
        
        if not payment_history.exists():
            # Несие тарихы жоқ - бейтарап ұпай
            return 150
        
        total_credits = payment_history.count()
        active_credits = payment_history.filter(is_active=True).count()
        
        # Белсенді несиелер саны
        if active_credits == 0:
            score += 50
        elif active_credits == 1:
            score += 30
        elif active_credits <= 2:
            score += 10
        else:
            score -= (active_credits - 2) * 30
        
        # Төлем мәртебесі
        for payment in payment_history:
            if payment.payment_status == 'on_time':
                score += 20
            elif payment.payment_status == 'partial':
                score += 5
            elif payment.payment_status == 'late':
                score -= payment.delays_count * 15
            elif payment.payment_status == 'missed':
                score -= 50
            
            # Кешіктірулер
            if payment.max_delay_days > 90:
                score -= 50
            elif payment.max_delay_days > 30:
                score -= 30
            elif payment.max_delay_days > 7:
                score -= 15
        
        return max(0, min(score, 300))
    
    def _calculate_property_score(self):
        """Мүлік бойынша ұпайды есептеу (максимум 150 ұпай)"""
        score = 0
        
        # Жылжымайтын мүлік
        if self.client.has_property:
            score += 80
        
        # Көлік құралы
        if self.client.has_vehicle:
            score += 40
        
        # Отбасылық жағдай
        if self.client.marital_status == 'married':
            score += 30
        elif self.client.marital_status == 'single':
            score += 15
        else:
            score += 10
        
        # Бағынушы адамдар
        dependents = self.client.dependents_count
        if dependents == 0:
            score += 0
        elif dependents <= 2:
            score -= 10
        elif dependents <= 4:
            score -= 25
        else:
            score -= 40
        
        return max(0, min(score, 150))
    
    def _calculate_age_score(self):
        """Жас бойынша ұпайды есептеу (максимум 100 ұпай)"""
        age = self.client.age
        
        # Оптималды жас - 25-45 аралығы
        if 30 <= age <= 45:
            return 100
        elif 25 <= age < 30:
            return 90
        elif 45 < age <= 55:
            return 85
        elif 22 <= age < 25:
            return 70
        elif 55 < age <= 65:
            return 60
        elif 18 <= age < 22:
            return 50
        elif age > 65:
            return 30
        else:
            return 0
    
    def get_risk_level(self, total_score):
        """Тәуекел деңгейін анықтау"""
        if total_score >= 800:
            return 'low'
        elif total_score >= 650:
            return 'medium'
        elif total_score >= 500:
            return 'high'
        else:
            return 'very_high'
    
    def get_decision(self, total_score, risk_level):
        """Шешім қабылдау"""
        monthly_income = float(self.client.monthly_income)
        monthly_payment = float(self.application.monthly_payment)
        dti = (monthly_payment / monthly_income) * 100 if monthly_income > 0 else 100
        
        if total_score >= 750 and dti <= 40:
            return 'approve'
        elif total_score >= 600 and dti <= 50:
            return 'approve_with_conditions'
        elif total_score >= 400:
            return 'manual_review'
        else:
            return 'reject'
    
    def calculate_max_credit_amount(self):
        """Ең жоғары несие сомасын есептеу"""
        monthly_income = float(self.client.monthly_income)
        
        # Табысқа байланысты максималды сома (DTI 40% бойынша)
        max_monthly_payment = monthly_income * 0.40
        
        # Аннуитеттік формула бойынша кері есептеу
        annual_rate = 0.18
        monthly_rate = annual_rate / 12
        term = self.application.term_months
        
        if monthly_rate == 0:
            max_amount = max_monthly_payment * term
        else:
            max_amount = max_monthly_payment * ((1 + monthly_rate) ** term - 1) / \
                        (monthly_rate * (1 + monthly_rate) ** term)
        
        return round(max_amount, 2)
    
    def get_recommended_rate(self, risk_level):
        """Тәуекел деңгейіне байланысты мөлшерлеме"""
        base_rate = Decimal('18.00')
        
        risk_premiums = {
            'low': Decimal('0.00'),
            'medium': Decimal('3.00'),
            'high': Decimal('7.00'),
            'very_high': Decimal('12.00'),
        }
        
        return base_rate + risk_premiums.get(risk_level, Decimal('15.00'))
    
    def generate_explanation(self, total_score, risk_level, decision):
        """Түсіндірме генерациялау"""
        explanations = []
        
        # Жалпы баға
        if total_score >= 800:
            explanations.append("Клиенттің несие қабілеттілігі өте жақсы.")
        elif total_score >= 650:
            explanations.append("Клиенттің несие қабілеттілігі жақсы.")
        elif total_score >= 500:
            explanations.append("Клиенттің несие қабілеттілігі орташа.")
        else:
            explanations.append("Клиенттің несие қабілеттілігі нашар.")
        
        # Табыс
        if self.scores['income'] >= 200:
            explanations.append("Табысы несие төлеуге толықтай жеткілікті.")
        elif self.scores['income'] >= 150:
            explanations.append("Табысы несие төлеуге жеткілікті, бірақ шектеулі.")
        else:
            explanations.append("Табысы несие төлеуге нашар жетеді.")
        
        # Жұмыс
        if self.scores['employment'] >= 150:
            explanations.append("Тұрақты жұмыс орны мен жақсы жұмыс өтілі бар.")
        elif self.scores['employment'] >= 100:
            explanations.append("Жұмыс орны бар, бірақ өтілі шектеулі.")
        else:
            explanations.append("Жұмыс жағдайы тұрақсыз.")
        
        # Несие тарихы
        if self.scores['credit_history'] >= 200:
            explanations.append("Несие тарихы тамаша.")
        elif self.scores['credit_history'] >= 150:
            explanations.append("Несие тарихы жақсы.")
        elif self.scores['credit_history'] >= 100:
            explanations.append("Несие тарихы орташа.")
        else:
            explanations.append("Несие тарихы нашар немесе жоқ.")
        
        return " ".join(explanations)
    
    def get_recommendations(self, decision):
        """Ұсыныстар генерациялау"""
        recommendations = []
        
        if decision == 'reject':
            recommendations.append("Несие сомасын азайтуды ұсынамыз.")
            recommendations.append("Несие мерзімін ұзартуды қарастырыңыз.")
            recommendations.append("Кепілдік немесе кепілгер ұсыну керек.")
        elif decision == 'manual_review':
            recommendations.append("Қолмен тексеру қажет.")
            recommendations.append("Қосымша кіріс көздерін растау қажет.")
        elif decision == 'approve_with_conditions':
            recommendations.append("Жоғары мөлшерлеме қолдану ұсынылады.")
            recommendations.append("Кепілдік талап ету керек.")
        
        return "\n".join(recommendations) if recommendations else ""


def assess_credit_application(credit_application, user=None):
    """
    Несие өтінішін бағалау функциясы
    
    Args:
        credit_application: CreditApplication объектісі
        user: Бағалауды жүргізген қызметкер (қалаулы)
    
    Returns:
        CreditAssessment объектісі
    """
    service = CreditScoringService(credit_application)
    
    # Барлық ұпайларды есептеу
    total_score, scores = service.calculate_all_scores()
    
    # Тәуекел деңгейі мен шешім
    risk_level = service.get_risk_level(total_score)
    decision = service.get_decision(total_score, risk_level)
    
    # Қосымша есептеулер
    max_credit_amount = service.calculate_max_credit_amount()
    recommended_rate = service.get_recommended_rate(risk_level)
    
    # Түсіндірме мен ұсыныстар
    explanation = service.generate_explanation(total_score, risk_level, decision)
    recommendations = service.get_recommendations(decision)
    
    # DTI есептеу
    monthly_income = float(credit_application.client.monthly_income)
    monthly_payment = float(credit_application.monthly_payment)
    dti = Decimal((monthly_payment / monthly_income) * 100) if monthly_income > 0 else Decimal('100')
    
    # Бағалау объектісін жасау немесе жаңарту
    assessment, created = CreditAssessment.objects.update_or_create(
        credit_application=credit_application,
        defaults={
            'credit_score': total_score,
            'risk_level': risk_level,
            'decision': decision,
            'income_score': scores['income'],
            'employment_score': scores['employment'],
            'credit_history_score': scores['credit_history'],
            'property_score': scores['property'],
            'age_score': scores['age'],
            'debt_to_income_ratio': dti,
            'max_credit_amount': max_credit_amount,
            'recommended_rate': recommended_rate,
            'explanation': explanation,
            'recommendations': recommendations,
            'calculated_by': user,
        }
    )
    
    # Өтініш мәртебесін жаңарту
    if decision == 'approve':
        credit_application.status = 'approved'
    elif decision == 'reject':
        credit_application.status = 'rejected'
    else:
        credit_application.status = 'additional_info'
    
    credit_application.save()
    
    return assessment
