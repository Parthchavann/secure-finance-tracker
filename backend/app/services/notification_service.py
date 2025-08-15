import os
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from ..models.alert import Alert
from ..models.budget import Budget
from ..models.user import User
from ..core.config import get_settings

settings = get_settings()


def send_budget_alert(db: Session, budget: Budget, alert_type: str, message: str):
    """Create and send budget alert."""
    # Create alert record
    alert = Alert(
        title=f"Budget Alert: {budget.name}",
        message=message,
        alert_type=alert_type,
        severity="warning" if "exceeded" in alert_type else "info",
        user_id=budget.user_id,
        budget_id=budget.id,
        alert_data=f'{{"budget_id": {budget.id}, "percentage_used": "{message}"}}'
    )
    
    db.add(alert)
    db.commit()
    db.refresh(alert)
    
    # Send notifications based on user preferences
    user = db.query(User).filter(User.id == budget.user_id).first()
    
    if user.email_notifications:
        send_email_notification(alert, user)
    
    if user.sms_notifications and user.phone_number:
        send_sms_notification(alert, user)


def send_email_notification(alert: Alert, user: User):
    """Send email notification using SendGrid."""
    if not settings.SENDGRID_API_KEY:
        print(f"Email notification not sent - SendGrid not configured: {alert.title}")
        return
    
    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail
        
        message = Mail(
            from_email=settings.FROM_EMAIL,
            to_emails=user.email,
            subject=f"Finance Tracker: {alert.title}",
            html_content=f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2 style="color: #333;">{alert.title}</h2>
                <p style="font-size: 16px; line-height: 1.5;">{alert.message}</p>
                <div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <p style="margin: 0; color: #666;">
                        This alert was generated on {alert.created_at.strftime('%Y-%m-%d at %H:%M')} UTC.
                    </p>
                </div>
                <p style="color: #666; font-size: 14px;">
                    You can manage your notification preferences in your account settings.
                </p>
            </div>
            """
        )
        
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        response = sg.send(message)
        
        # Update alert record
        alert.is_sent_email = True
        alert.email_sent_at = datetime.utcnow()
        
        print(f"Email sent successfully: {alert.title} (Status: {response.status_code})")
        
    except Exception as e:
        print(f"Failed to send email notification: {str(e)}")


def send_sms_notification(alert: Alert, user: User):
    """Send SMS notification using Twilio."""
    if not all([settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN, settings.TWILIO_PHONE_NUMBER]):
        print(f"SMS notification not sent - Twilio not configured: {alert.title}")
        return
    
    try:
        from twilio.rest import Client
        
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        message_body = f"{alert.title}: {alert.message}"
        
        message = client.messages.create(
            body=message_body,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=user.phone_number
        )
        
        # Update alert record
        alert.is_sent_sms = True
        alert.sms_sent_at = datetime.utcnow()
        
        print(f"SMS sent successfully: {alert.title} (SID: {message.sid})")
        
    except Exception as e:
        print(f"Failed to send SMS notification: {str(e)}")


def send_suspicious_activity_alert(db: Session, user_id: int, transaction_data: dict):
    """Send alert for suspicious spending activity."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return
    
    alert = Alert(
        title="Suspicious Activity Detected",
        message=f"Unusual spending pattern detected: {transaction_data.get('description', 'Unknown transaction')}",
        alert_type="suspicious_activity",
        severity="warning",
        user_id=user_id,
        alert_data=str(transaction_data)
    )
    
    db.add(alert)
    db.commit()
    db.refresh(alert)
    
    if user.email_notifications:
        send_email_notification(alert, user)
    
    if user.sms_notifications and user.phone_number:
        send_sms_notification(alert, user)


def mark_alert_as_read(db: Session, alert_id: int, user_id: int):
    """Mark an alert as read."""
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.user_id == user_id
    ).first()
    
    if alert and not alert.is_read:
        alert.is_read = True
        alert.read_at = datetime.utcnow()
        db.commit()
    
    return alert