import streamlit as st
import requests
import pandas as pd
import time
import os
from datetime import datetime
import plotly.express as px

API_KEY = "COLOQUE_SUA_API_KEY_AQUI"
BANCO_DADOS = "banco_ips_clientes.csv"

def verificar_ip(ip):
    url = f"https://api.ip2location.io/?key={API_KEY}&ip={ip}"
    try:
        response = requests.get(url)
        dados = response.json()
        is_proxy = dados.get("is_proxy", False)
        usage_type = dados.get("usage_type", "Desconhecido")
        provedor = dados.get("as", "Desconhecido")
        status = "REJEITADO" if is_proxy or usage_type == "RES" else "APROVADO"
            
        return {"IP": ip, "Status": status, "Proxy/VPN": "Sim" if is_proxy else "Não", "Tipo": usage_type, "Provedor": provedor}
    except Exception as e:
        return None

def ip_ja_cadastrado(ip_novo):
    if os.path.exists(BANCO_DADOS):
        df = pd.read_csv(BANCO_DADOS)
        return ip_novo in df["IP"].values
    return False

def salvar_no_banco(ip, cliente, conta, usuario):
    novo_dado = pd.DataFrame([{
        "IP": ip,
        "Cliente": cliente,
        "Conta": conta,
        "Data": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "Adicionado Por": usuario
    }])
    if not os.path.exists(BANCO_DADOS):
        novo_dado.to_csv(BANCO_DADOS, index=False)
    else:
        novo_dado.to_csv(BANCO_DADOS, mode='a', header=False, index=False)

# MUDANÇA: Agora a função de apagar aceita uma LISTA de IPs para ser mais rápida
def apagar_do_banco(lista_ips):
    if os.path.exists(BANCO_DADOS):
        df = pd.read_csv(BANCO_DADOS)
        # Mantém no banco apenas quem NÃO ESTÁ na lista de exclusão
        df = df[~df["IP"].isin(lista_ips)]
        df.to_csv(BANCO_DADOS, index=False)

# --- INTERFACE ---
st.set_page_config(page_title="Validador & Whitelist", page_icon="🛡️", layout="wide")

st.title("🛡️ Sistema de Gestão de Whitelist")

if "resultados_verificacao" not in st.session_state:
    st.session_state.resultados_verificacao = []

aba1, aba2, aba3 = st.tabs(["🔍 Verificar & Adicionar", "➕ Cadastro Manual (Lote)", "📊 Dashboard & Gerenciamento"])

# --- ABA 1: Verificador Inteligente ---
with aba1:
    ips_input = st.text_area("Lista de IPs a verificar (Cole vários de uma vez):", height=150, placeholder="Ex:\n8.8.8.8\n1.1.1.1")
    
    if st.button("Verificar Segurança"):
        if ips_input:
            ips = [ip.strip() for ip in ips_input.split('\n') if ip.strip()]
            barra = st.progress(0)
            resultados = []
            for i, ip in enumerate(ips):
                res = verificar_ip(ip)
                if res: 
                    res["Já Cadastrado?"] = "✅ Sim" if ip_ja_cadastrado(ip) else "❌ Não"
                    resultados.append(res)
                barra.progress((i + 1) / len(ips))
                time.sleep(1)
            st.session_state.resultados_verificacao = resultados
        else:
            st.warning("Cole pelo menos um IP.")

    if st.session_state.resultados_verificacao:
        st.dataframe(pd.DataFrame(st.session_state.resultados_verificacao), use_container_width=True)
        
        ips_aprovados = [r["IP"] for r in st.session_state.resultados_verificacao if r["Status"] == "APROVADO" and r["Já Cadastrado?"] == "❌ Não"]
        ips_ja_existem = [r["IP"] for r in st.session_state.resultados_verificacao if r["Já Cadastrado?"] == "✅ Sim"]
        
        if ips_ja_existem:
            st.info(f"ℹ️ Alguns IPs verificados já constam na sua Whitelist e foram ocultados do formulário de adição.")
            
        if ips_aprovados:
            st.success("✅ IPs seguros e novos encontrados! Você pode adicioná-los à Whitelist agora.")
            with st.form("form_add_rapido"):
                st.write("**Adicionar IPs Aprovados em Lote**")
                col1, col2 = st.columns(2)
                with col1:
                    ips_selecionados = st.multiselect("IPs a serem adicionados", ips_aprovados, default=ips_aprovados)
                    cliente = st.selectbox("Cliente (Aplicado a todos os IPs acima)", ["Simpay", "SAQ", "Cartwave", "Adopay"])
                with col2:
                    conta = st.text_input("Número da Conta (Somente números)")
                    usuario = st.text_input("Seu Nome (Quem está adicionando)")
                
                if st.form_submit_button("Salvar Lote na Whitelist"):
                    if not ips_selecionados:
                        st.error("❌ Selecione pelo menos um IP na lista!")
                    elif not usuario.strip():
                        st.error("❌ O campo 'Seu Nome' é obrigatório!")
                    elif not conta.strip() or not conta.isdigit():
                        st.error("❌ O número da Conta é obrigatório e deve conter apenas números!")
                    else:
                        for ip_selec in ips_selecionados:
                            salvar_no_banco(ip_selec, cliente, conta, usuario)
                        st.success(f"✅ {len(ips_selecionados)} IP(s) salvo(s) com sucesso para o cliente {cliente}! Vá para o Dashboard para ver.")
                        st.session_state.resultados_verificacao = []
                        time.sleep(2)
                        st.rerun()
        elif not ips_ja_existem:
            st.error("❌ Nenhum IP passou no teste de segurança. Todos são Proxies, VPNs ou Residenciais.")

# --- ABA 2: Adicionar Direto (AGORA EM LOTE) ---
with aba2:
    st.subheader("Cadastro Manual de IPs (Já verificados)")
    with st.form("form_adicionar_manual"):
        col1, col2 = st.columns(2)
        with col1:
            ips_manuais_input = st.text_area("Endereço(s) de IP (Um por linha ou espaço)", placeholder="Ex:\n8.8.8.8\n1.1.1.1", height=150)
            cliente = st.selectbox("Selecione o Cliente", ["Simpay", "SAQ", "Cartwave", "Adopay"])
        with col2:
            conta = st.text_input("Número da Conta (Somente números)")
            usuario = st.text_input("Seu Nome")
        
        if st.form_submit_button("Salvar no Banco de Dados"):
            # Permite separar por quebra de linha ou espaço
            ips_manuais = ips_manuais_input.replace('\n', ' ').replace(',', ' ').split()
            
            if not ips_manuais:
                st.error("❌ Pelo menos um Endereço de IP é obrigatório!")
            elif not usuario.strip():
                st.error("❌ O campo 'Seu Nome' é obrigatório!")
            elif not conta.strip() or not conta.isdigit():
                st.error("❌ O número da Conta é obrigatório e deve conter apenas números!")
            else:
                sucessos = 0
                ja_cadastrados = []
                
                for ip_manual in ips_manuais:
                    if ip_ja_cadastrado(ip_manual):
                        ja_cadastrados.append(ip_manual)
                    else:
                        salvar_no_banco(ip_manual, cliente, conta, usuario)
                        sucessos += 1
                
                if sucessos > 0:
                    st.success(f"✅ {sucessos} IP(s) salvo(s) com sucesso!")
                if ja_cadastrados:
                    st.warning(f"⚠️ {len(ja_cadastrados)} IP(s) já estavam cadastrados e foram ignorados: {', '.join(ja_cadastrados)}")
                
                if sucessos > 0 or ja_cadastrados:
                    time.sleep(3)
                    st.rerun()

# --- ABA 3: DASHBOARD & GERENCIAMENTO ---
with aba3:
    st.subheader("📊 Métricas da Whitelist")
    if os.path.exists(BANCO_DADOS):
        df = pd.read_csv(BANCO_DADOS)
        
        if not df.empty:
            total_ips = len(df)
            top_cliente = df['Cliente'].value_counts().idxmax()
            
            c1, c2, c3 = st.columns(3)
            c1.metric(label="Total de IPs na Whitelist", value=total_ips)
            c2.metric(label="Cliente Principal", value=top_cliente)
            c3.metric(label="Último Adicionado", value=df['IP'].iloc[-1])
            
            st.divider()
            
            colA, colB = st.columns(2)
            with colA:
                st.write("**Distribuição por Cliente**")
                fig_pie = px.pie(df, names='Cliente', hole=0.4, color_discrete_sequence=px.colors.sequential.Teal)
                st.plotly_chart(fig_pie, use_container_width=True)
                
            with colB:
                st.write("**Evolução de Adições**")
                df['Apenas_Data'] = df['Data'].str.split(' ').str[0]
                contagem_datas = df['Apenas_Data'].value_counts().reset_index()
                contagem_datas.columns = ['Data', 'Quantidade']
                fig_bar = px.bar(contagem_datas, x='Data', y='Quantidade', text='Quantidade')
                st.plotly_chart(fig_bar, use_container_width=True)

            st.divider()
            st.write("**Auditoria Detalhada**")
            cliente_filtro = st.selectbox("Filtrar Tabela por Cliente:", ["Todos"] + list(df["Cliente"].unique()))
            
            if cliente_filtro != "Todos":
                df_filtrado = df[df["Cliente"] == cliente_filtro]
            else:
                df_filtrado = df
                
            st.dataframe(df_filtrado.drop(columns=['Apenas_Data'], errors='ignore'), use_container_width=True)
            
            st.divider()
            st.subheader("🗑️ Gerenciar IPs Registrados")
            with st.expander("Clique aqui para apagar IPs da Whitelist"):
                
                # MUDANÇA: Agora é uma text_area e o código quebra os IPs pelos espaços!
                ips_para_apagar_input = st.text_area("Cole a lista de IPs que deseja remover (separados por espaço ou linha):")
                
                if st.button("🚨 Buscar e Apagar IP(s)", type="primary"):
                    # Normaliza a entrada trocando vírgulas e "enters" por espaço, e depois separa na lista
                    ips_limpos = ips_para_apagar_input.replace(',', ' ').replace('\n', ' ').split()
                    
                    if not ips_limpos:
                        st.warning("⚠️ Cole ou digite pelo menos um IP no campo acima.")
                    else:
                        apagados = []
                        nao_encontrados = []
                        
                        for ip in ips_limpos:
                            if ip_ja_cadastrado(ip):
                                apagados.append(ip)
                            else:
                                nao_encontrados.append(ip)
                        
                        if apagados:
                            # Manda apagar todos de uma vez
                            apagar_do_banco(apagados)
                            st.success(f"✅ {len(apagados)} IP(s) removido(s) com sucesso!")
                        
                        if nao_encontrados:
                            st.error(f"❌ {len(nao_encontrados)} IP(s) não foram encontrados no banco: {', '.join(nao_encontrados)}")
                        
                        if apagados:
                            time.sleep(3) 
                            st.rerun() 
                    
        else:
            st.info("O banco de dados existe, mas está vazio.")
    else:
        st.info("Nenhum IP foi registrado ainda.")