# Estágio 1: Builder - Instala as dependências em um ambiente temporário
FROM python:3.12-slim as builder

WORKDIR /app

# Copia apenas o arquivo de dependências
COPY requirements.txt .

# Instala as dependências
RUN pip install --no-cache-dir -r requirements.txt

# Estágio 2: Final - Cria a imagem final, mais leve
FROM python:3.12-slim

WORKDIR /app

# Copia o ambiente Python com as dependências
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages

# ---> A LINHA MÁGICA: Copia os executáveis gerados (como o comando 'streamlit') <---
COPY --from=builder /usr/local/bin /usr/local/bin

# Copia TODOS os arquivos da sua aplicação
COPY . .

# Expõe a porta padrão do Streamlit
EXPOSE 8501

# Comando para rodar a aplicação
CMD ["streamlit", "run", "main.py"]