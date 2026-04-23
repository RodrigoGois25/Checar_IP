import streamlit as st
import time

def inicializar_estado():
    if "autenticado" not in st.session_state:
        st.session_state.autenticado = False
    if "exigir_mfa" not in st.session_state:
        st.session_state.exigir_mfa = False

def renderizar_login():
    col1, col2, col3 = st.columns([1, 1.5, 1])
    
    with col2:
        st.markdown("<h1 style='text-align: center;'>🔐 Acesso Corporativo</h1>", unsafe_allow_html=True)
        st.write("")
        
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
        else:
            aba_login, aba_cadastro = st.tabs(["Entrar", "Cadastrar Novo Usuário"])
            
            with aba_login:
                st.text_input("E-mail corporativo", placeholder="seu.nome@empresa.com")
                st.text_input("Senha", type="password", placeholder="••••••••")
                
                if st.button("Entrar no Sistema", type="primary", use_container_width=True):
                    st.session_state.exigir_mfa = True 
                    st.rerun()
                
                st.divider()
                st.markdown("<p style='text-align: center; color: gray;'>Ou acesse usando SSO</p>", unsafe_allow_html=True)
                
                if st.button("🟦 Entrar com Microsoft", use_container_width=True):
                    st.session_state.exigir_mfa = True 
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

def renderizar_sidebar_logout():
    with st.sidebar:
        st.success("👤 Autenticado via SSO")
        st.write("**Nível de Acesso:** Administrador")
        st.divider()
        if st.button("Sair (Logout)", use_container_width=True):
            st.session_state.autenticado = False
            st.rerun()