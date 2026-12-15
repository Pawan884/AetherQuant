import os, ssl, smtplib, httpx
from email.message import EmailMessage

def configured():
    return bool((os.getenv('BREVO_API_KEY') and os.getenv('EMAIL_FROM')) or (os.getenv('SMTP_USER') and os.getenv('SMTP_PASSWORD')))

def send(email,subject,body):
    if os.getenv('BREVO_API_KEY') and os.getenv('EMAIL_FROM'):
        r=httpx.post('https://api.brevo.com/v3/smtp/email',headers={'api-key':os.environ['BREVO_API_KEY']},json={'sender':{'email':os.environ['EMAIL_FROM']},'to':[{'email':email}],'subject':subject,'textContent':body},timeout=15);r.raise_for_status();return
    msg=EmailMessage();msg['From']=os.environ['SMTP_USER'];msg['To']=email;msg['Subject']=subject;msg.set_content(body)
    with smtplib.SMTP_SSL(os.getenv('SMTP_HOST','smtp.gmail.com'),int(os.getenv('SMTP_PORT','465')),context=ssl.create_default_context(),timeout=15) as s:s.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD']);s.send_message(msg)
