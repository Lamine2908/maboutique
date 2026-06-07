"""
pdf_facture.py — Génération des factures PDF professionnelles avec ReportLab.
Crée un PDF formaté avec en-tête boutique, lignes de vente et total.
"""

import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from django.utils import timezone


# Palette de couleurs de la boutique
BLEU_FONCE = colors.HexColor('#1e3a5f')
GRIS_CLAIR = colors.HexColor('#f5f5f5')
GRIS_MOYEN = colors.HexColor('#cccccc')
NOIR = colors.black


def generer_facture_pdf(facture) -> bytes:
    """
    Génère le PDF d'une facture et retourne les bytes du fichier.
    
    Args:
        facture: Instance du modèle Facture avec sa Vente associée.
    
    Returns:
        bytes: Contenu brut du fichier PDF.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # --- Style personnalisé ---
    style_titre = ParagraphStyle(
        'titre', parent=styles['Title'],
        fontSize=22, textColor=BLEU_FONCE,
        spaceAfter=6, alignment=TA_LEFT, fontName='Helvetica-Bold'
    )
    style_sous_titre = ParagraphStyle(
        'sousTitre', parent=styles['Normal'],
        fontSize=10, textColor=colors.grey,
        spaceAfter=4, alignment=TA_LEFT
    )
    style_normal = ParagraphStyle(
        'normal', parent=styles['Normal'],
        fontSize=9, spaceAfter=3
    )
    style_droite = ParagraphStyle(
        'droite', parent=styles['Normal'],
        fontSize=9, alignment=TA_RIGHT
    )
    style_total = ParagraphStyle(
        'total', parent=styles['Normal'],
        fontSize=12, textColor=BLEU_FONCE,
        alignment=TA_RIGHT, fontName='Helvetica-Bold'
    )
    style_footer = ParagraphStyle(
        'footer', parent=styles['Normal'],
        fontSize=8, textColor=colors.grey,
        alignment=TA_CENTER
    )

    vente = facture.vente

    # ===== EN-TÊTE BOUTIQUE =====
    header_data = [
        [
            Paragraph('<b>🏪 KHALIL BUSINESS</b>', ParagraphStyle(
                'boutique', fontSize=18, textColor=BLEU_FONCE, fontName='Helvetica-Bold'
            )),
            Paragraph(
                f'<b>FACTURE</b><br/>'
                f'<font color="grey" size="9">N° {facture.numero_facture}</font>',
                ParagraphStyle('num', fontSize=16, alignment=TA_RIGHT,
                               textColor=BLEU_FONCE, fontName='Helvetica-Bold')
            )
        ]
    ]
    header_table = Table(header_data, colWidths=[9 * cm, 8 * cm])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(header_table)

    # Infos boutique
    elements.append(Spacer(1, 0.3 * cm))
    infos_boutique = Table([
        [
            Paragraph(
                'Marche Keur Niang, Touba, Sénégal<br/>'
                'Tél : +221 77 663 60 06<br/>'
                'Email : khalil@gmail.com<br/>',
                style_normal
            ),
            Paragraph(
                f'<b>Date d\'émission :</b> {facture.date_emission.strftime("%d/%m/%Y %H:%M")}<br/>'
                f'<b>Date de vente :</b> {vente.date.strftime("%d/%m/%Y")}<br/>'
                f'<b>Vendeur :</b> {vente.vendeur.get_full_name() or vente.vendeur.username}<br/>'
                f'<b>N° Vente :</b> {vente.numero_vente}',
                ParagraphStyle('infos_date', fontSize=9, alignment=TA_RIGHT)
            )
        ]
    ], colWidths=[9 * cm, 8 * cm])
    elements.append(infos_boutique)

    elements.append(Spacer(1, 0.4 * cm))
    elements.append(HRFlowable(width="100%", thickness=2, color=BLEU_FONCE))
    elements.append(Spacer(1, 0.4 * cm))

    # ===== INFOS CLIENT =====
    elements.append(Paragraph(f'<b>FACTURÉ À :</b> TELEPHONE : {vente.telephone}', ParagraphStyle(
        'label', fontSize=9, textColor=colors.grey
    )))
    elements.append(Paragraph(
        f'<b>{vente.client or "Client anonyme"}</b>',
        ParagraphStyle('client', fontSize=11, textColor=BLEU_FONCE, fontName='Helvetica-Bold')
    ))
    elements.append(Spacer(1, 0.5 * cm))

    # ===== TABLEAU DES PRODUITS =====
    # En-têtes du tableau
    table_header = ['#', 'Produit', 'Code', 'Qté', 'Prix unitaire', 'Sous-total']
    lignes = vente.lignes.all()

    rows = [table_header]
    for i, ligne in enumerate(lignes, 1):
        rows.append([
            str(i),
            ligne.produit.nom,
            ligne.produit.code_produit,
            str(ligne.quantite),
            f"{ligne.prix_unitaire:,.0f} FCFA",
            f"{ligne.sous_total:,.0f} FCFA",
        ])

    produits_table = Table(rows, colWidths=[0.8*cm, 6.5*cm, 2.5*cm, 1.2*cm, 3*cm, 3*cm])
    produits_table.setStyle(TableStyle([
        # En-tête
        ('BACKGROUND', (0, 0), (-1, 0), BLEU_FONCE),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, 0), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        # Lignes de données
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, GRIS_CLAIR]),
        ('ALIGN', (0, 1), (0, -1), 'CENTER'),   # numéro
        ('ALIGN', (3, 1), (3, -1), 'CENTER'),   # quantité
        ('ALIGN', (4, 1), (-1, -1), 'RIGHT'),   # prix
        ('TOPPADDING', (0, 1), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        ('LEFTPADDING', (1, 0), (1, -1), 8),
        # Bordures
        ('GRID', (0, 0), (-1, -1), 0.5, GRIS_MOYEN),
        ('LINEBELOW', (0, 0), (-1, 0), 1.5, BLEU_FONCE),
    ]))
    elements.append(produits_table)

    elements.append(Spacer(1, 0.5 * cm))

    # ===== TOTAUX =====
    total_data = [
        ['', 'Sous-total HT :', f"{vente.total:,.0f} FCFA"],
        ['', 'TVA (-) :', f" - FCFA"],
        ['', 'TOTAL TTC :', f"{vente.total:,.0f} FCFA"],
    ]
    total_table = Table(total_data, colWidths=[9.5 * cm, 4 * cm, 3.5 * cm])
    total_table.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        # Ligne total final
        ('BACKGROUND', (0, 2), (-1, 2), BLEU_FONCE),
        ('TEXTCOLOR', (0, 2), (-1, 2), colors.white),
        ('FONTNAME', (1, 2), (-1, 2), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 2), (-1, 2), 11),
        ('TOPPADDING', (0, 2), (-1, 2), 8),
        ('BOTTOMPADDING', (0, 2), (-1, 2), 8),
    ]))
    elements.append(total_table)

    elements.append(Spacer(1, 1 * cm))

    # ===== NOTE =====
    if vente.note:
        elements.append(HRFlowable(width="100%", thickness=0.5, color=GRIS_MOYEN))
        elements.append(Spacer(1, 0.3 * cm))
        elements.append(Paragraph(f'<b>Note :</b> {vente.note}', style_normal))

    elements.append(Spacer(1, 1.5 * cm))

    # ===== PIED DE PAGE =====
    elements.append(HRFlowable(width="100%", thickness=0.5, color=GRIS_MOYEN))
    elements.append(Spacer(1, 0.3 * cm))
    elements.append(Paragraph(
        'Merci pour votre confiance. Cette facture a été générée automatiquement et fait foi.',
        style_footer
    ))
    elements.append(Paragraph(
        f'Ma Boutique — RCCM : SN-DKR-2024-B-12345 — NINEA : 00000000 2B3',
        style_footer
    ))

    doc.build(elements)
    return buffer.getvalue()
