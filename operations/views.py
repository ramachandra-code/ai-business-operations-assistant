import os
import pandas as pd

from io import BytesIO

from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from openpyxl.styles import Font, PatternFill, Alignment

from .models import BusinessFile


# ==========================================
# REQUIRED CSV COLUMNS
# ==========================================

REQUIRED_COLUMNS = [
    'Date',
    'Product',
    'Category',
    'Quantity',
    'Unit_Price',
    'Region',
    'Total_Sales'
]


# ==========================================
# UPLOAD BUSINESS FILE
# ==========================================

@login_required
def upload_file(request):

    if request.method == 'POST':

        uploaded_file = request.FILES.get('file')

        if uploaded_file:

            extension = os.path.splitext(uploaded_file.name)[1].lower()

            if extension != '.csv':
                messages.error(request, 'Only CSV files are allowed.')
                return redirect('upload_file')

            BusinessFile.objects.create(
                user=request.user,
                file=uploaded_file
            )

            messages.success(request, 'CSV uploaded successfully!')
            return redirect('upload_file')

        messages.error(request, 'Please select a file.')

    files = BusinessFile.objects.filter(user=request.user)

    return render(request, 'operations/upload.html', {
        'files': files
    })


# ==========================================
# ANALYZE BUSINESS DATA
# ==========================================

@login_required
def analyze_file(request, file_id):

    business_file = get_object_or_404(
        BusinessFile,
        id=file_id,
        user=request.user
    )

    # Read CSV
    try:
        with business_file.file.open('rb') as csv_file:
            df = pd.read_csv(csv_file)

    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError
    ):
        messages.error(request, 'Invalid or empty CSV file.')
        return redirect('upload_file')

    # Check empty dataset
    if df.empty:
        messages.error(request, 'The CSV file contains no data.')
        return redirect('upload_file')

    # Validate required columns
    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        messages.error(
            request,
            f'Missing required columns: {", ".join(missing_columns)}'
        )
        return redirect('upload_file')

    # Detect duplicate records
    duplicate_rows = df.duplicated().sum()

    # Detect missing values
    missing_values = df.isnull().sum().sum()

    if missing_values > 0:
        messages.error(
            request,
            f'Your CSV contains {missing_values} missing values. '
            'Please correct the data and upload again.'
        )
        return redirect('upload_file')

    # Validate numeric columns
    for column in ['Quantity', 'Unit_Price', 'Total_Sales']:

        df[column] = pd.to_numeric(
            df[column],
            errors='coerce'
        )

        if df[column].isna().any():
            messages.error(
                request,
                f'Column {column} contains invalid numeric values.'
            )
            return redirect('upload_file')

    # Validate date column
    df['Date'] = pd.to_datetime(
        df['Date'],
        errors='coerce'
    )

    if df['Date'].isnull().any():
        messages.error(
            request,
            'CSV contains invalid or missing dates.'
        )
        return redirect('upload_file')

    # ======================================
    # DATE RANGE FILTERING
    # ======================================

    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    filtered_df = df.copy()

    start_date_value = None
    end_date_value = None

    if start_date:
        try:
            start_date_value = pd.to_datetime(
                start_date,
                format='%Y-%m-%d',
                errors='raise'
            )
        except (ValueError, TypeError):
            messages.error(request, 'Invalid start date.')
            return redirect('analyze_file', file_id=file_id)

    if end_date:
        try:
            end_date_value = pd.to_datetime(
                end_date,
                format='%Y-%m-%d',
                errors='raise'
            )
        except (ValueError, TypeError):
            messages.error(request, 'Invalid end date.')
            return redirect('analyze_file', file_id=file_id)

    # Validate date range
    if (
        start_date_value is not None
        and end_date_value is not None
        and start_date_value > end_date_value
    ):
        messages.error(
            request,
            'Start date cannot be after end date.'
        )
        return redirect('analyze_file', file_id=file_id)

    # Apply start date
    if start_date_value is not None:
        filtered_df = filtered_df[
            filtered_df['Date'] >= start_date_value
        ]

    # Apply end date
    if end_date_value is not None:
        filtered_df = filtered_df[
            filtered_df['Date'] < (
                end_date_value + pd.Timedelta(days=1)
            )
        ]

    if filtered_df.empty:
        messages.error(
            request,
            'No records found for the selected date range.'
        )
        return redirect('analyze_file', file_id=file_id)

    df = filtered_df.copy()

    # ======================================
    # DATASET SUMMARY
    # ======================================

    total_rows = len(df)
    total_columns = len(df.columns)

    # ======================================
    # BUSINESS ANALYTICS
    # ======================================

    total_sales = df['Total_Sales'].sum()
    average_sales = df['Total_Sales'].mean()
    highest_sale = df['Total_Sales'].max()
    lowest_sale = df['Total_Sales'].min()

    total_products = df['Product'].nunique()
    total_quantity = df['Quantity'].sum()

    # Product-wise analysis
    product_sales = df.groupby('Product')['Total_Sales'].sum()

    # Region-wise analysis
    region_sales = df.groupby('Region')['Total_Sales'].sum()

    # ======================================
    # MONTHLY SALES ANALYSIS
    # ======================================

    df['Month'] = df['Date'].dt.to_period('M')

    monthly_sales = df.groupby('Month')['Total_Sales'].sum()

    monthly_labels = monthly_sales.index.astype(str).tolist()
    monthly_values = monthly_sales.tolist()

    # ======================================
    # BUSINESS INSIGHTS
    # ======================================

    top_product = product_sales.idxmax()
    top_product_revenue = product_sales.max()

    lowest_product = product_sales.idxmin()
    lowest_product_revenue = product_sales.min()

    best_region = region_sales.idxmax()
    best_region_revenue = region_sales.max()

    # Regional revenue contribution
    if total_sales != 0:

        region_contribution = (
            (region_sales / total_sales) * 100
        ).round(2)

    else:

        region_contribution = pd.Series(
            0.0,
            index=region_sales.index
        )

    # ======================================
    # SEND DATA TO HTML
    # ======================================

    return render(request, 'operations/analysis.html', {

        'data': df.to_html(index=False),

        'file_id': business_file.id,

        # Dataset Summary
        'total_rows': total_rows,
        'total_columns': total_columns,

        # Business Analytics
        'total_sales': total_sales,
        'average_sales': average_sales,
        'highest_sale': highest_sale,
        'lowest_sale': lowest_sale,

        'total_products': total_products,
        'total_quantity': total_quantity,

        'duplicate_rows': duplicate_rows,
        'missing_values': missing_values,

        # Product Chart
        'product_labels': product_sales.index.tolist(),
        'product_values': product_sales.values.tolist(),

        # Region Chart
        'region_labels': region_sales.index.tolist(),
        'region_values': region_sales.values.tolist(),

        # Monthly Chart
        'monthly_labels': monthly_labels,
        'monthly_values': monthly_values,

        # Business Insights
        'top_product': top_product,
        'top_product_revenue': top_product_revenue,

        'lowest_product': lowest_product,
        'lowest_product_revenue': lowest_product_revenue,

        'best_region': best_region,
        'best_region_revenue': best_region_revenue,

        'region_contribution': region_contribution.to_dict(),

        # Date Filters
        'start_date': start_date,
        'end_date': end_date,

    })


# ==========================================
# DOWNLOAD EXCEL REPORT
# ==========================================

@login_required
def download_report(request, file_id):

    business_file = get_object_or_404(
        BusinessFile,
        id=file_id,
        user=request.user
    )

    # Read original CSV
    try:
        with business_file.file.open('rb') as csv_file:
            df = pd.read_csv(csv_file)

    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError
    ):
        messages.error(
            request,
            'Unable to generate report from this CSV.'
        )
        return redirect('upload_file')

    # ======================================
    # VALIDATE CSV DATA
    # ======================================

    if df.empty:
        messages.error(request, 'The CSV file contains no data.')
        return redirect('upload_file')

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        messages.error(
            request,
            f'Missing required columns: {", ".join(missing_columns)}'
        )
        return redirect('upload_file')

    if df.isnull().sum().sum() > 0:
        messages.error(
            request,
            'CSV contains missing values. Please correct the data.'
        )
        return redirect('upload_file')

    # Validate numeric columns
    for column in ['Quantity', 'Unit_Price', 'Total_Sales']:

        df[column] = pd.to_numeric(
            df[column],
            errors='coerce'
        )

        if df[column].isna().any():
            messages.error(
                request,
                f'Column {column} contains invalid numeric values.'
            )
            return redirect('upload_file')

    # Validate date column
    df['Date'] = pd.to_datetime(
        df['Date'],
        errors='coerce'
    )

    if df['Date'].isnull().any():
        messages.error(request, 'CSV contains invalid dates.')
        return redirect('upload_file')

    # ======================================
    # APPLY DATE FILTER
    # ======================================

    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    filtered_df = df.copy()

    start_date_value = None
    end_date_value = None

    if start_date:
        try:
            start_date_value = pd.to_datetime(
                start_date,
                format='%Y-%m-%d',
                errors='raise'
            )
        except (ValueError, TypeError):
            messages.error(request, 'Invalid start date.')
            return redirect('analyze_file', file_id=file_id)

    if end_date:
        try:
            end_date_value = pd.to_datetime(
                end_date,
                format='%Y-%m-%d',
                errors='raise'
            )
        except (ValueError, TypeError):
            messages.error(request, 'Invalid end date.')
            return redirect('analyze_file', file_id=file_id)

    if (
        start_date_value is not None
        and end_date_value is not None
        and start_date_value > end_date_value
    ):
        messages.error(
            request,
            'Start date cannot be after end date.'
        )
        return redirect('analyze_file', file_id=file_id)

    if start_date_value is not None:
        filtered_df = filtered_df[
            filtered_df['Date'] >= start_date_value
        ]

    if end_date_value is not None:
        filtered_df = filtered_df[
            filtered_df['Date'] < (
                end_date_value + pd.Timedelta(days=1)
            )
        ]

    if filtered_df.empty:
        messages.error(
            request,
            'No records found for the selected date range.'
        )
        return redirect('analyze_file', file_id=file_id)

    df = filtered_df.copy()

    # ======================================
    # CREATE EXCEL REPORT
    # ======================================

    output = BytesIO()

    summary = pd.DataFrame({

        'Metric': [
            'Total Rows',
            'Total Columns',
            'Total Products',
            'Total Revenue',
            'Average Sales',
            'Highest Sale',
            'Lowest Sale'
        ],

        'Value': [
            len(df),
            len(df.columns),
            df['Product'].nunique(),
            df['Total_Sales'].sum(),
            df['Total_Sales'].mean(),
            df['Total_Sales'].max(),
            df['Total_Sales'].min()
        ]

    })

    with pd.ExcelWriter(output, engine='openpyxl') as writer:

        summary.to_excel(
            writer,
            sheet_name='Summary',
            index=False
        )

        df.to_excel(
            writer,
            sheet_name='Business Data',
            index=False
        )

        # ==================================
        # EXCEL FORMATTING
        # ==================================

        for worksheet in writer.sheets.values():

            # Heading formatting
            for cell in worksheet[1]:

                cell.font = Font(
                    bold=True,
                    color="FFFFFF"
                )

                cell.fill = PatternFill(
                    start_color="1F4E78",
                    end_color="1F4E78",
                    fill_type="solid"
                )

                cell.alignment = Alignment(
                    horizontal="center"
                )

            # Adjust column widths
            for column in worksheet.columns:

                max_length = 0
                column_letter = column[0].column_letter

                for cell in column:

                    if cell.value is not None:
                        max_length = max(
                            max_length,
                            len(str(cell.value))
                        )

                worksheet.column_dimensions[
                    column_letter
                ].width = max_length + 4

            # Freeze heading row
            worksheet.freeze_panes = "A2"

        # ==================================
        # CURRENCY FORMATTING
        # ==================================

        currency_format = '"₹"#,##0.00'

        # Summary sheet
        summary_ws = writer.sheets['Summary']

        for row in range(2, summary_ws.max_row + 1):

            metric = summary_ws.cell(
                row=row,
                column=1
            ).value

            if metric in [
                'Total Revenue',
                'Average Sales',
                'Highest Sale',
                'Lowest Sale'
            ]:

                summary_ws.cell(
                    row=row,
                    column=2
                ).number_format = currency_format

        # Business Data sheet
        business_ws = writer.sheets['Business Data']

        for cell in business_ws[1]:

            if cell.value in ['Unit_Price', 'Total_Sales']:

                for row in range(2, business_ws.max_row + 1):

                    business_ws.cell(
                        row=row,
                        column=cell.column
                    ).number_format = currency_format

    # ======================================
    # DOWNLOAD EXCEL FILE
    # ======================================

    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        )
    )

    response['Content-Disposition'] = (
        'attachment; filename="business_report.xlsx"'
    )

    return response