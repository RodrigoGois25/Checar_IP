# Estágio 1: Builder - Instala as dependências em um ambiente temporário
FROM python:3.12-slim as builder

WORKDIR /app

# Instala quaisquer dependências de sistema que possam ser necessárias para compilar as libs Python
# RUN apt-get update && apt-get install -y build-essential

# Copia apenas o arquivo de dependências para aproveitar o cache do Docker
COPY requirements.txt .

# Instala as dependências
RUN pip install --no-cache-dir -r requirements.txt

# Estágio 2: Final - Cria a imagem final, mais leve
FROM python:3.12-slim

WORKDIR /app

# Copia o ambiente Python com as dependências já instaladas do estágio anterior
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages

# Copia o código da sua aplicação
COPY app_web.py .

# Expõe a porta padrão do Streamlit
EXPOSE 8501

# Comando para rodar a aplicação
CMD ["streamlit", "run", "app_web.py"]