import os
import requests
import hashlib
import hmac
import json
from datetime import datetime
from flask import current_app

class PaystackPayment:
    def __init__(self):
        self.secret_key = os.environ.get('PAYSTACK_SECRET_KEY')
        self.public_key = os.environ.get('PAYSTACK_PUBLIC_KEY')
        self.base_url = 'https://api.paystack.co'
        self.headers = {
            'Authorization': f'Bearer {self.secret_key}',
            'Content-Type': 'application/json'
        }
    
    def initialize_payment(self, email, amount, plan_name, user_id, callback_url=None):
        """Initialize a payment transaction"""
        url = f'{self.base_url}/transaction/initialize'
        
        # Convert amount to kobo (Paystack uses kobo, not naira)
        amount_in_kobo = int(amount * 100)
        
        data = {
            'email': email,
            'amount': amount_in_kobo,
            'currency': 'NGN',
            'reference': self.generate_reference(user_id, plan_name),
            'callback_url': callback_url,
            'metadata': {
                'user_id': user_id,
                'plan': plan_name,
                'custom_fields': [
                    {
                        'display_name': 'Plan',
                        'variable_name': 'plan',
                        'value': plan_name
                    }
                ]
            }
        }
        
        try:
            response = requests.post(url, json=data, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f'Paystack initialization error: {str(e)}')
            return {'status': False, 'message': 'Payment initialization failed'}
    
    def verify_payment(self, reference):
        """Verify a payment transaction"""
        url = f'{self.base_url}/transaction/verify/{reference}'
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f'Paystack verification error: {str(e)}')
            return {'status': False, 'message': 'Payment verification failed'}
    
    def create_plan(self, name, amount, interval='monthly'):
        """Create a subscription plan"""
        url = f'{self.base_url}/plan'
        
        # Convert amount to kobo
        amount_in_kobo = int(amount * 100)
        
        data = {
            'name': name,
            'amount': amount_in_kobo,
            'interval': interval,
            'currency': 'NGN'
        }
        
        try:
            response = requests.post(url, json=data, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f'Paystack plan creation error: {str(e)}')
            return {'status': False, 'message': 'Plan creation failed'}
    
    def create_subscription(self, customer_email, plan_code):
        """Create a subscription for a customer"""
        url = f'{self.base_url}/subscription'
        
        data = {
            'customer': customer_email,
            'plan': plan_code
        }
        
        try:
            response = requests.post(url, json=data, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f'Paystack subscription error: {str(e)}')
            return {'status': False, 'message': 'Subscription creation failed'}
    
    def get_customer(self, email):
        """Get customer details"""
        url = f'{self.base_url}/customer/{email}'
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f'Paystack customer retrieval error: {str(e)}')
            return {'status': False, 'message': 'Customer retrieval failed'}
    
    def list_transactions(self, customer_id=None, status=None, per_page=50):
        """List transactions with optional filters"""
        url = f'{self.base_url}/transaction'
        params = {'perPage': per_page}
        
        if customer_id:
            params['customer'] = customer_id
        if status:
            params['status'] = status
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f'Paystack transaction list error: {str(e)}')
            return {'status': False, 'message': 'Transaction list retrieval failed'}
    
    def generate_reference(self, user_id, plan_name):
        """Generate a unique payment reference"""
        timestamp = str(int(datetime.now().timestamp()))
        reference = f"DEVNEST_{user_id}_{plan_name}_{timestamp}"
        return reference
    
    def verify_webhook_signature(self, payload, signature):
        """Verify webhook signature from Paystack"""
        if not self.secret_key:
            return False
        
        computed_signature = hmac.new(
            self.secret_key.encode('utf-8'),
            payload,
            hashlib.sha512
        ).hexdigest()
        
        return hmac.compare_digest(computed_signature, signature)
    
    def handle_webhook_event(self, event_data):
        """Process webhook events from Paystack"""
        event_type = event_data.get('event')
        data = event_data.get('data', {})
        
        if event_type == 'charge.success':
            return self.handle_successful_payment(data)
        elif event_type == 'subscription.create':
            return self.handle_subscription_created(data)
        elif event_type == 'subscription.disable':
            return self.handle_subscription_cancelled(data)
        elif event_type == 'invoice.create':
            return self.handle_invoice_created(data)
        
        return {'status': 'ignored', 'message': f'Unhandled event type: {event_type}'}
    
    def handle_successful_payment(self, data):
        """Handle successful payment webhook"""
        reference = data.get('reference')
        amount = data.get('amount') / 100  # Convert from kobo to naira
        customer_email = data.get('customer', {}).get('email')
        metadata = data.get('metadata', {})
        
        return {
            'status': 'success',
            'reference': reference,
            'amount': amount,
            'email': customer_email,
            'metadata': metadata
        }
    
    def handle_subscription_created(self, data):
        """Handle subscription creation webhook"""
        subscription_code = data.get('subscription_code')
        customer_email = data.get('customer', {}).get('email')
        plan = data.get('plan', {})
        
        return {
            'status': 'subscription_created',
            'subscription_code': subscription_code,
            'email': customer_email,
            'plan': plan
        }
    
    def handle_subscription_cancelled(self, data):
        """Handle subscription cancellation webhook"""
        subscription_code = data.get('subscription_code')
        customer_email = data.get('customer', {}).get('email')
        
        return {
            'status': 'subscription_cancelled',
            'subscription_code': subscription_code,
            'email': customer_email
        }
    
    def handle_invoice_created(self, data):
        """Handle invoice creation webhook"""
        invoice_code = data.get('invoice_code')
        customer_email = data.get('customer', {}).get('email')
        amount = data.get('amount') / 100
        
        return {
            'status': 'invoice_created',
            'invoice_code': invoice_code,
            'email': customer_email,
            'amount': amount
        }

# Initialize Paystack instance
paystack = PaystackPayment()