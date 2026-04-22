import streamlit as st
import requests
import pandas as pd
import time
import os
from datetime import datetime
import plotly.express as px
import ipaddress

# Use variáveis de ambiente. No Streamlit Cloud, use st.secrets["IP2LOCATION_API_KEY"]
API_KEY = os.getenv("IP2LOCATION_API_KEY", "COLOQUE_SUA_API_KEY_AQUI")
BANCO_DADOS = "banco_ips_clientes.csv" # Ajustado para rodar localmente mais fácil

def verificar_ip(ip):
    try:
        # Valida se a string é realmente um IPv4 ou IPv6 válido antes de gastar cota da API
        ipaddress.ip_address(ip)
    except ValueError:
        return None
        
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

def obter_ips_cadastrados():
    """Lê o banco apenas uma vez e retorna um SET para buscas super rápidas O(1)"""
    if os.path.exists(BANCO_DADOS):
        df = pd.read_csv(BANCO_DADOS)
        return set(df["IP"].values)
    return set()

@st.cache_data
def carregar_dados():
    """Lê o CSV do disco e o mantém em cache na memória."""
    if os.path.exists(BANCO_DADOS):
        return pd.read_csv(BANCO_DADOS)
    return pd.DataFrame(columns=["IP", "Cliente", "Conta", "Data", "Adicionado Por"])

def salvar_no_banco_lote(ips, cliente, conta, usuario):
    """Salva múltiplos IPs de uma única vez abrindo o arquivo CSV apenas uma vez"""
    if not ips:
        return
        
    data_atual = datetime.now().strftime("%d/%m/%Y %H:%M")
    novos_dados = [{"IP": ip, "Cliente": cliente, "Conta": conta, "Data": data_atual, "Adicionado Por": usuario} for ip in ips]
    
    df_novos = pd.DataFrame(novos_dados)
    if not os.path.exists(BANCO_DADOS):
        df_novos.to_csv(BANCO_DADOS, index=False)
    else:
        df_novos.to_csv(BANCO_DADOS, mode='a', header=False, index=False)
    carregar_dados.clear() # Invalida o cache para forçar a releitura

def apagar_do_banco(lista_ips):
    df = carregar_dados()
    if not df.empty:
        df = df[~df["IP"].isin(lista_ips)]
        df.to_csv(BANCO_DADOS, index=False)
        carregar_dados.clear() # Invalida o cache


# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Validador & Whitelist", page_icon="🛡️", layout="wide")

# --- GERENCIAMENTO DE ESTADO (LOGIN FAKE) ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
if "exigir_mfa" not in st.session_state:
    st.session_state.exigir_mfa = False

# ==========================================
#           TELA DE LOGIN (MOCK)
# ==========================================
if not st.session_state.autenticado:
    # Centralizando o visual de login usando colunas
    col1, col2, col3 = st.columns([1, 1.5, 1])
    
    with col2:
        st.markdown("<h1 style='text-align: center;'>🔐 Acesso Corporativo</h1>", unsafe_allow_html=True)
        st.write("")
        
        # ETAPA 2: MFA
        if st.session_state.exigir_mfa:
            st.info("📲 Um código de verificação foi enviado para o seu aplicativo autenticador (MFA).")
            codigo_mfa = st.text_input("Código de 6 dígitos", max_chars=6)
            
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if st.button("Verificar e Entrar", type="primary", use_container_width=True):
                    if len(codigo_mfa) == 6:
                        st.session_state.autenticado = True
                        st.session_state.exigir_mfa = False
                        st.rerun()
                    else:
                        st.error("Código inválido.")
            with col_btn2:
                if st.button("Voltar", use_container_width=True):
                    st.session_state.exigir_mfa = False
                    st.rerun()
                    
        # ETAPA 1: LOGIN / CADASTRO
        else:
            aba_login, aba_cadastro = st.tabs(["Entrar", "Cadastrar Novo Usuário"])
            
            with aba_login:
                st.text_input("E-mail corporativo", placeholder="seu.nome@empresa.com")
                st.text_input("Senha", type="password", placeholder="••••••••")
                
                if st.button("Entrar no Sistema", type="primary", use_container_width=True):
                    st.session_state.exigir_mfa = True # Aciona o MFA fake
                    st.rerun()
                
                st.divider()
                st.markdown("<p style='text-align: center; color: gray;'>Ou acesse usando SSO</p>", unsafe_allow_html=True)
                
                if st.button("🟦 Entrar com Microsoft", use_container_width=True):
                    st.session_state.exigir_mfa = True # Aciona o MFA fake
                    st.rerun()
            
            with aba_cadastro:
                st.text_input("Nome Completo")
                st.text_input("E-mail Corporativo")
                st.text_input("Cargo / Departamento")
                st.text_input("Crie uma Senha", type="password")
                
                if st.button("Solicitar Acesso", type="primary", use_container_width=True):
                    st.success("✅ Solicitação enviada! Seus gestores receberão o pedido para aprovação.")
                    time.sleep(3)
                    st.rerun()

# ==========================================
#           SISTEMA PRINCIPAL
# ==========================================
else:
    # --- BARRA LATERAL (LOGOUT) ---
    with st.sidebar:
        st.success("👤 Autenticado via SSO")
        st.write("**Nível de Acesso:** Administrador")
        st.divider()
        if st.button("Sair (Logout)", use_container_width=True):
            st.session_state.autenticado = False
            st.rerun()

    # --- O SEU CÓDIGO ORIGINAL COMEÇA AQUI ---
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
                ips_existentes = obter_ips_cadastrados()
                for i, ip in enumerate(ips):
                    res = verificar_ip(ip)
                    if res: 
                        res["Já Cadastrado?"] = "✅ Sim" if ip in ips_existentes else "❌ Não"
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
                            salvar_no_banco_lote(ips_selecionados, cliente, conta, usuario)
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
                    ips_existentes = obter_ips_cadastrados()
                    ips_para_salvar = []
                    
                    for ip_manual in ips_manuais:
                        if ip_manual in ips_existentes:
                            ja_cadastrados.append(ip_manual)
                        else:
                            ips_para_salvar.append(ip_manual)
                    
                    if ips_para_salvar:
                        salvar_no_banco_lote(ips_para_salvar, cliente, conta, usuario)
                        sucessos = len(ips_para_salvar)
                        st.success(f"✅ {sucessos} IP(s) salvo(s) com sucesso!")
                    if ja_cadastrados:
                        st.warning(f"⚠️ {len(ja_cadastrados)} IP(s) já estavam cadastrados e foram ignorados: {', '.join(ja_cadastrados)}")
                    
                    if sucessos > 0 or ja_cadastrados:
                        time.sleep(3)
                        st.rerun()

    # --- ABA 3: DASHBOARD & GERENCIAMENTO ---
    with aba3:
        st.subheader("📊 Métricas da Whitelist")
        df = carregar_dados()
        if not df.empty:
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
                    
                    ips_para_apagar_input = st.text_area("Cole a lista de IPs que deseja remover (separados por espaço ou linha):")
                    
                    if st.button("🚨 Buscar e Apagar IP(s)", type="primary"):
                        ips_limpos = ips_para_apagar_input.replace(',', ' ').replace('\n', ' ').split()
                        
                        if not ips_limpos:
                            st.warning("⚠️ Cole ou digite pelo menos um IP no campo acima.")
                        else:
                            apagados = []
                            nao_encontrados = []
                            ips_existentes = obter_ips_cadastrados()
                            
                            for ip in ips_limpos:
                                if ip in ips_existentes:
                                    apagados.append(ip)
                                else:
                                    nao_encontrados.append(ip)
                            
                            if apagados:
                                apagar_do_banco(apagados)
                                st.success(f"✅ {len(apagados)} IP(s) removido(s) com sucesso!")
                            
                            if nao_encontrados:
                                st.error(f"❌ {len(nao_encontrados)} IP(s) não foram encontrados no banco: {', '.join(nao_encontrados)}")
                            
                            if apagados:
                                time.sleep(3) 
                                st.rerun() 
                        
        else:
            st.info("Nenhum IP foi registrado ainda.")