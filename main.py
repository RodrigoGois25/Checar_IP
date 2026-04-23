import streamlit as st
import pandas as pd
import time
import plotly.express as px
import plotly.graph_objects as go # Importação adicionada para o Gráfico de Velocímetro [cite: 254]

# Importando nossos módulos isolados
import auth
import database as db
import api_ip2location as api

st.set_page_config(page_title="Validador & Whitelist", page_icon="🛡️", layout="wide")
auth.inicializar_estado()

if not st.session_state.autenticado:
    auth.renderizar_login()

else:
    auth.renderizar_sidebar_logout()

    st.title("🛡️ Sistema de Gestão de Whitelist")

    if "resultados_verificacao" not in st.session_state:
        st.session_state.resultados_verificacao = []

    aba1, aba2 = st.tabs(["🔍 Verificar & Adicionar", "📊 Dashboard & Auditoria"])

    # --- ABA 1: Verificador Inteligente ---
    with aba1:
        ips_input = st.text_area("Lista de IPs a verificar (Cole vários de uma vez):", height=150, placeholder="Ex:\n8.8.8.8\n1.1.1.1")
        
        if st.button("Verificar Segurança"):
            if ips_input:
                ips = [ip.strip() for ip in ips_input.split('\n') if ip.strip()]
                barra = st.progress(0)
                resultados = []
                ips_existentes = db.obter_ips_cadastrados()
                
                for i, ip in enumerate(ips):
                    res = api.verificar_ip(ip)
                    if res: 
                        if res["Status"] not in ["INVÁLIDO", "ERRO"]:
                            res["Já Cadastrado?"] = "✅ Sim" if ip in ips_existentes else "❌ Não"
                        else:
                            res["Já Cadastrado?"] = "-"
                        resultados.append(res)
                    barra.progress((i + 1) / len(ips))
                    time.sleep(0.5) 
                st.session_state.resultados_verificacao = resultados
            else:
                st.warning("Cole pelo menos um IP.")

        if st.session_state.resultados_verificacao:
            df_visual = pd.DataFrame(st.session_state.resultados_verificacao).drop(columns=['Raw_Data'], errors='ignore')
            st.dataframe(df_visual, use_container_width=True)
            
            # MODO DEBUG 
            st.write("---")
            st.write("🕵️ **Modo Debug: Retorno Bruto da API IP2Location**")
            for res in st.session_state.resultados_verificacao:
                with st.expander(f"Ver dados JSON do IP: {res['IP']}"):
                    st.json(res.get("Raw_Data", {}))
            st.write("---")
            
            ips_aprovados = [r["IP"] for r in st.session_state.resultados_verificacao if r["Status"] == "APROVADO" and r["Já Cadastrado?"] == "❌ Não"]
            ips_invalidos = [r["IP"] for r in st.session_state.resultados_verificacao if r["Status"] == "INVÁLIDO"]
            ips_ja_existem = [r["IP"] for r in st.session_state.resultados_verificacao if r["Já Cadastrado?"] == "✅ Sim"]
            
            if ips_invalidos:
                st.error(f"⚠️ Atenção: Foram encontrados IPs escritos de forma incorreta: {', '.join(ips_invalidos)}")
            
            if ips_ja_existem:
                st.info(f"ℹ️ Alguns IPs verificados já constam na sua Whitelist e foram ocultados do formulário de adição.")
                
            if ips_aprovados:
                st.success("✅ IPs seguros encontrados! Adicione-os à Whitelist agora.")
                with st.form("form_add_rapido"):
                    col1, col2 = st.columns(2)
                    with col1:
                        ips_selecionados = st.multiselect("IPs a serem adicionados", ips_aprovados, default=ips_aprovados)
                        cliente = st.selectbox("Cliente (Aplicado a todos)", ["Simpay", "SAQ", "Cartwave", "Adopay"])
                    with col2:
                        conta = st.text_input("Número da Conta (Somente números)")
                        usuario = st.text_input("Seu Nome (Quem está adicionando)")
                    
                    if st.form_submit_button("Salvar Lote na Whitelist"):
                        if not ips_selecionados or not usuario.strip() or not conta.strip() or not conta.isdigit():
                            st.error("❌ Preencha todos os campos corretamente! A conta deve conter apenas números.")
                        else:
                            db.salvar_no_banco_lote(ips_selecionados, cliente, conta, usuario)
                            st.success(f"✅ {len(ips_selecionados)} IP(s) salvo(s) com sucesso!")
                            st.session_state.resultados_verificacao = []
                            time.sleep(2)
                            st.rerun()

    # --- ABA 2: DASHBOARD & GERENCIAMENTO ---
    with aba2:
        st.subheader("📊 Métricas e Auditoria da Whitelist")
        df = db.carregar_dados()
        
        if not df.empty:
            total_ips = len(df)
            top_cliente = df['Cliente'].value_counts().idxmax()
            
            c1, c2, c3 = st.columns(3)
            c1.metric(label="Total de IPs na Whitelist", value=total_ips)
            c2.metric(label="Cliente Principal", value=top_cliente)
            c3.metric(label="Último Adicionado", value=df['IP'].iloc[-1])
            
            st.divider()
            
            # ==========================================
            # NOVO: GRÁFICO DE CONSUMO DA API
            # ==========================================
            st.write("**📡 Monitor de Consumo da API (Plano Gratuito)**")
            
            limite_mensal = 49,999
            
            # Estamos usando o total de IPs da base como estimativa temporária[cite: 252].
            consumo_estimado = total_ips 
            
            fig_gauge = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = consumo_estimado,
                title = {'text': "Requisições Realizadas neste Mês"},
                domain = {'x': [0, 1], 'y': [0, 1]},
                gauge = {
                    'axis': {'range': [None, limite_mensal], 'tickwidth': 1, 'tickcolor': "darkblue"},
                    'bar': {'color': "#1f77b4"},
                    'bgcolor': "white",
                    'borderwidth': 2,
                    'bordercolor': "gray",
                    'steps': [
                        {'range': [0, 35000], 'color': "rgba(0, 255, 0, 0.2)"},   # Verde
                        {'range': [35000, 45000], 'color': "rgba(255, 255, 0, 0.3)"}, # Amarelo
                        {'range': [45000, 50000], 'color': "rgba(255, 0, 0, 0.3)"}],  # Vermelho
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 49000} 
                }
            ))
            
            fig_gauge.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=20))
            
            st.plotly_chart(fig_gauge, use_container_width=True)
            # ==========================================
            
            st.divider()
            
            st.write("**Lista de IPs Ativos**")
            st.dataframe(df, use_container_width=True)
            
            st.divider()
            st.subheader("🗑️ Remoção de IPs (Requer Auditoria)")
            with st.expander("Clique aqui para apagar IPs da Whitelist"):
                
                ips_para_apagar_input = st.text_area("Cole a lista de IPs que deseja remover:")
                
                colA, colB = st.columns(2)
                with colA:
                    usuario_exclusao = st.text_input("Seu Nome (Obrigatório para registro):")
                with colB:
                    motivo_exclusao = st.text_input("Motivo da exclusão (Obrigatório):", placeholder="Ex: Encerramento de contrato, IP rotacionado...")
                
                if st.button("🚨 Buscar e Apagar IP(s)", type="primary"):
                    ips_limpos = ips_para_apagar_input.replace(',', ' ').replace('\n', ' ').split()
                    
                    if not ips_limpos:
                        st.warning("⚠️ Insira pelo menos um IP.")
                    elif not usuario_exclusao.strip() or not motivo_exclusao.strip():
                        st.error("❌ O preenchimento do Seu Nome e do Motivo são obrigatórios para a exclusão!")
                    else:
                        apagados = [ip for ip in ips_limpos if ip in db.obter_ips_cadastrados()]
                        nao_encontrados = [ip for ip in ips_limpos if ip not in db.obter_ips_cadastrados()]
                        
                        if apagados:
                            db.apagar_do_banco(apagados, usuario_exclusao, motivo_exclusao)
                            st.success(f"✅ {len(apagados)} IP(s) removido(s) e registrado(s) no Log com sucesso!")
                        
                        if nao_encontrados:
                            st.error(f"❌ {len(nao_encontrados)} IP(s) não foram encontrados no banco: {', '.join(nao_encontrados)}")
                        
                        if apagados:
                            time.sleep(3) 
                            st.rerun() 
            
            st.divider()
            st.subheader("📖 Log Histórico de Exclusões")
            df_logs = db.carregar_logs()
            if not df_logs.empty:
                st.dataframe(df_logs, use_container_width=True)
            else:
                st.info("Nenhuma exclusão registrada até o momento.")
        else:
            st.info("Nenhum IP foi registrado ainda.")