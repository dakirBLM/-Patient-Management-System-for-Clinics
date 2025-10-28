from django.shortcuts import render, redirect
from django.views.generic import ListView, CreateView, UpdateView
from django.db import models
from .models import Client, Analysis
from .forms import ClientForm
from django.db.models import Q 
from django.http import HttpResponse
from datetime import datetime, timedelta
import csv
import os
from django.conf import settings
import json
from django.db import transaction

# PDF Generation Imports
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Table, TableStyle, 
                               Spacer, Image)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register standard fonts once at module level


class ClientListView(ListView):
    model = Client
    template_name = 'clinic/client_list.html'
    context_object_name = 'clients'
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset()
        search_query = self.request.GET.get('search')
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        payment_status = self.request.GET.get('payment_status')
        
        if search_query:
            queryset = queryset.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query)
            )
        
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        
        if not date_from and not date_to:
            five_days_ago = datetime.now() - timedelta(days=5)
            queryset = queryset.filter(date__gte=five_days_ago)
        
       
    
        if payment_status in dict(Client.PAYMENT_STATUS_CHOICES).keys():
            queryset = queryset.filter(payment_status=payment_status)
        
        if not date_from and not date_to:
            five_days_ago = datetime.now() - timedelta(days=5)
            queryset = queryset.filter(date__gte=five_days_ago)
        
        return queryset.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('search', '')
        context['date_from'] = self.request.GET.get('date_from', '')
        context['date_to'] = self.request.GET.get('date_to', '')
        context['active_payment_filter'] = self.request.GET.get('payment_status', '')
        return context

def export_clients_csv(request):
    queryset = Client.objects.all()
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if date_from:
        queryset = queryset.filter(date__gte=date_from)
    if date_to:
        queryset = queryset.filter(date__lte=date_to)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="clients_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Name', 'Phone', 'Date', 'Total Price', 'Payment Status'])
    
    for client in queryset:
        writer.writerow([
            client.unique_code,
            f"{client.first_name} {client.last_name}",
            client.phone,
            client.date.strftime('%Y-%m-%d'),
            client.total_price,
            client.get_payment_status_display()
        ])
    
    return response

from io import BytesIO
from datetime import datetime
from django.http import HttpResponse
from django.db.models import Q
from django.conf import settings
import os
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Table, TableStyle, 
    Spacer, Image
)
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from .models import Client

def export_clients_pdf(request):
    # Get filtered queryset with payment_status filter added
    queryset = Client.objects.all().prefetch_related('analyses')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    search_query = request.GET.get('search')
    payment_status = request.GET.get('payment_status')
    
    # Apply filters
    if search_query:
        queryset = queryset.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    if date_from:
        queryset = queryset.filter(date__gte=date_from)
    if date_to:
        queryset = queryset.filter(date__lte=date_to)
    if payment_status in dict(Client.PAYMENT_STATUS_CHOICES).keys():
        queryset = queryset.filter(payment_status=payment_status)

    # Create PDF response
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="clients_report.pdf"'

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, 
                          rightMargin=10, leftMargin=10,
                          topMargin=10, bottomMargin=10)
    elements = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    styles.add(ParagraphStyle(
        name='Header1',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        alignment=1,
        spaceAfter=20,
        textColor=colors.HexColor('#2c3e50')
    ))
    
    styles.add(ParagraphStyle(
        name='AnalysesText',
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        spaceBefore=4,
        spaceAfter=4,
       
    ))

    # Add clinic header
    try:
        logo_path = '/Users/macbook/Desktop/clinic_system/clinic/static/clinic/Capture d’écran 2025-06-14 à 18.10.44.png'
        if os.path.exists(logo_path):
            logo = Image(logo_path, width=2*inch, height=1*inch)
            elements.append(logo)
    except Exception as e:
        print(f"Error loading logo: {e}")
    
    elements.append(Paragraph("Client Analysis Report", styles['Header1']))
    
    # Add filter info
    filter_text = []
    if date_from or date_to:
        filter_text.append(f"<b>Period:</b> {date_from or 'Start'}")
    if search_query:
        filter_text.append(f"<b>Search:</b> {search_query}")
    if payment_status:
        filter_text.append(f"<b>Payment Status:</b> {dict(Client.PAYMENT_STATUS_CHOICES).get(payment_status)}")
    if filter_text:
        elements.append(Paragraph(" | ".join(filter_text), styles['BodyText']))
    
    elements.append(Spacer(1, 0.25*inch))

    # Prepare data with optimized columns
    data = [['Client Code', 'Full Name', 'Age', 'Date', 'Analyses']]
    
    for client in queryset:
        # Calculate age if birth_date exists in your model
        age = getattr(client, 'age', 'N/A')
        
        # Format analyses as wrapped text
        analyses_names = ",\n ".join([a.name for a in client.analyses.all()])
        analyses_paragraph = Paragraph(analyses_names, styles['AnalysesText'])
        
        data.append([
            client.unique_code,
            f"{client.first_name} {client.last_name}",
            age,
            client.date.strftime('%Y-%m-%d'),
            analyses_paragraph  # This will be wrapped
        ])

    # Create table with adjusted column widths
    col_widths = [0.8*inch, 1.5*inch, 0.6*inch, 1*inch, 4*inch]
    table = Table(data, colWidths=col_widths, repeatRows=1)
    
    # Table styling
    table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#3498db')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('LEADING', (0,0), (-1,-1), 14),
        
        # Body rows
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 10),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8f9fa')),
        ('TEXTCOLOR', (0,1), (-1,-1), colors.HexColor('#2c3e50')),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('ALIGN', (1,1), (1,-1), 'LEFT'),  # Left-align name
        ('ALIGN', (4,1), (4,-1), 'LEFT'),  # Left-align analyses
        ('VALIGN', (0,0), (-1,-1), 'TOP'),  # Align to top for multi-line cells
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8f9fa')]),
    ]))

    elements.append(table)
    
    # Add footer
    elements.append(Spacer(1, 0.25*inch))
    elements.append(Paragraph(
        f"Report generated on {datetime.now().strftime('%Y-%m-%d %H:%M')} | Total Clients: {len(data)-1}",
        ParagraphStyle(name='Footer', fontName='Helvetica', fontSize=8, textColor=colors.gray)
    ))

    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    return response
class ClientCreateView(CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'clinic/client_form.html'
    success_url = '/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            analyses = Analysis.objects.values('id', 'price')
            context['analyses_json'] = json.dumps(
                {str(a['id']): float(a['price']) for a in analyses},
                default=str
            )
        except Exception as e:
            context['analyses_json'] = '{}'
        return context

    @transaction.atomic
    def form_valid(self, form):
        try:
            client = form.save(commit=False)
            selected_analyses = form.cleaned_data.get('analyses', [])
            
            client.total_price = sum(analysis.price for analysis in selected_analyses)
            client.amount_remaining = client.total_price - (client.amount_paid or 0)
            
            if client.amount_remaining <= 0 and client.total_price > 0:
                client.payment_status = 'FULL'
            elif client.amount_paid and client.amount_paid > 0:
                client.payment_status = 'PART'
            else:
                client.payment_status = 'NONE'
            
            client.save()
            form.save_m2m()
            return super().form_valid(form)
            
        except Exception as e:
            form.add_error(None, f"Error saving client: {str(e)}")
            return self.form_invalid(form)

class ClientUpdateView(UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'clinic/client_form.html'
    success_url = '/'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        analyses = Analysis.objects.values('id', 'price')
        context['analyses_json'] = json.dumps(
            {str(a['id']): float(a['price']) for a in analyses},
            default=str
        )
        return context
    
    @transaction.atomic
    def form_valid(self, form):
        client = form.save(commit=False)
        selected_analyses = form.cleaned_data['analyses']
        
        client.total_price = sum(analysis.price for analysis in selected_analyses)
        client.amount_remaining = client.total_price - client.amount_paid
        
        if client.amount_remaining <= 0:
            client.payment_status = 'FULL'
        elif client.amount_paid > 0:
            client.payment_status = 'PART'
        else:
            client.payment_status = 'NONE'
            
        client.save()
        form.save_m2m()
        return redirect(self.success_url)