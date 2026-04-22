FROM python:3.12-slim

WORKDIR /app

# Copia e instala as dependências
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código do seu aplicativo
COPY app_web.py .

# Libera a porta e dá o comando de ligar
EXPOSE 8501
CMD ["streamlit", "run", "app_web.py", "--server.port=8501", "--server.address=0.0.0.0"]


