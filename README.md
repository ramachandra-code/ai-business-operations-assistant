# AI-Powered Business Operations Assistant

This project is a web-based application developed to help businesses understand and analyze their operational data. Users can upload CSV files, view sales insights, generate Excel reports, and ask questions about their data using an AI assistant.
I built this project using Django and MySQL, with Pandas for data analysis and Google's Gemini API for AI-powered responses.

## Features
- **User Authentication:** Users can register, log in, and access their dashboard.
- **CSV File Upload:** Upload business datasets for analysis.
- **Business Analytics:** Calculate total revenue, average sales, highest and lowest sales, quantity sold, and product counts.
- **Data Visualization:** Display product-wise, region-wise, and monthly sales using charts.
- **Date Filtering:** Filter business data based on a selected date range.
- **Excel Reports:** Generate downloadable Excel reports from uploaded datasets.
- **AI Assistant:** Ask questions about uploaded business data and receive AI-generated answers.
- **Data Retrieval:** Retrieve relevant information from the selected dataset before sending the context to the Gemini API.

## Technologies Used
- Python
- Django
- MySQL
- Pandas
- Google Gemini API
- HTML
- CSS
- JavaScript
- Chart.js
- OpenPyXL
- Git and GitHub

## How It Works
1. A user creates an account and logs in.
2. The user uploads a business dataset in CSV format.
3. The application processes the uploaded file using Pandas.
4. Business metrics are calculated and displayed on the dashboard.
5. Charts help users understand sales performance.
6. Users can generate Excel reports.
7. The AI assistant retrieves relevant information from the selected dataset and uses Google's Gemini API to generate answers to business-related questions.

## Project Setup
- Python
- MySQL Server
- Git
- Google Gemini API key

### 1. Clone the Repository
```bash
git clone https://github.com/ramachandra-code/ai-business-operations-assistant.git
```
```bash
cd ai-business-operations-assistant
```
### 2. Create a Virtual Environment
```bash
python -m venv venv
```
Activate it on Windows:
```powershell
venv\Scripts\Activate.ps1
```
### 3. Install Dependencies
```bash
pip install -r requirements.txt
```
### 4. Create the MySQL Database
Open MySQL and execute:
```sql
CREATE DATABASE business_operations_db;
```
### 5. Configure Environment Variables

Create a `.env` file in the project root and add:

```env
GEMINI_API_KEY=your_api_key
DJANGO_SECRET_KEY=your_secret_key
MYSQL_PASSWORD=your_mysql_password
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

Use your own credentials. Keep this file private.
### 6. Apply Migrations
```bash
python manage.py migrate
```
### 7. Run the Application
```bash
python manage.py runserver
```
Open the application:
http://127.0.0.1:8000/

## AI Assistant
The AI assistant uses Google's Gemini API to answer questions about uploaded business datasets.
The current implementation uses keyword-based retrieval to find relevant dataset information and provides that information as context to the AI model.
It is a basic RAG-style implementation and does not currently use a vector database or embedding-based search.

## Current Status
The main application features, including authentication, CSV uploads, business analytics, charts, Excel reports, and the AI assistant, have been implemented.
Docker containerization and cloud deployment are not implemented yet.
## Future Improvements
- Docker integration for application containerization.
- Improved data retrieval techniques.
- Additional business analytics features.
- Application deployment.

