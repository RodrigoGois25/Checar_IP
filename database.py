import pandas as pd
import os
from datetime import datetime
import streamlit as st

BANCO_DADOS = "banco_ips_clientes.csv"
ARQUIVO_LOG = "log_exclusoes.csv"

@st.cache_data
def carregar_dados():
    if os.path.exists(BANCO_DADOS):
        return pd.read_csv(BANCO_DADOS)
    return pd.DataFrame(columns=["IP", "Cliente", "Conta", "Data", "Adicionado Por"])

@st.cache_data
def carregar_logs():
    if os.path.exists(ARQUIVO_LOG):
        return pd.read_csv(ARQUIVO_LOG)
    return pd.DataFrame(columns=["IP", "Deletado Por", "Data", "Motivo"])

def obter_ips_cadastrados():
    df = carregar_dados()
    if not df.empty:
        return set(df["IP"].values)
    return set()

def salvar_no_banco_lote(ips, cliente, conta, usuario):
    if not ips:
        return
        
    data_atual = datetime.now().strftime("%d/%m/%Y %H:%M")
    novos_dados = [{"IP": ip, "Cliente": cliente, "Conta": conta, "Data": data_atual, "Adicionado Por": usuario} for ip in ips]
    
    df_novos = pd.DataFrame(novos_dados)
    if not os.path.exists(BANCO_DADOS):
        df_novos.to_csv(BANCO_DADOS, index=False)
    else:
        df_novos.to_csv(BANCO_DADOS, mode='a', header=False, index=False)
    carregar_dados.clear() 

def apagar_do_banco(lista_ips, usuario, motivo):
    """Apaga os IPs e grava a ação no log de auditoria."""
    df = carregar_dados()
    if not df.empty:
        # Pega apenas os IPs que realmente estavam no banco antes de apagar
        ips_para_apagar = df[df["IP"].isin(lista_ips)]["IP"].tolist()
        
        if ips_para_apagar:
            # Apaga do banco principal
            df = df[~df["IP"].isin(lista_ips)]
            df.to_csv(BANCO_DADOS, index=False)
            carregar_dados.clear()
            
            # Grava no log de exclusões
            data_atual = datetime.now().strftime("%d/%m/%Y %H:%M")
            novos_logs = [{"IP": ip, "Deletado Por": usuario, "Data": data_atual, "Motivo": motivo} for ip in ips_para_apagar]
            df_logs = pd.DataFrame(novos_logs)
            
            if not os.path.exists(ARQUIVO_LOG):
                df_logs.to_csv(ARQUIVO_LOG, index=False)
            else:
                df_logs.to_csv(ARQUIVO_LOG, mode='a', header=False, index=False)
            carregar_logs.clear()