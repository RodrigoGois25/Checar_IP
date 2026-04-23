import requests
import os
import ipaddress

# Use variáveis de ambiente
API_KEY = os.getenv("IP2LOCATION_API_KEY", "FBD1D3FB1863EF5DCA1DCD050D6A4DFC")

def verificar_ip(ip):
    # 1. Validação Sintática de IP
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        return {
            "IP": ip, 
            "Status": "INVÁLIDO", 
            "Proxy/VPN": "-", 
            "Tipo": "-", 
            "Provedor": "Formato de IP Incorreto",
            "Raw_Data": {"Erro": "Formato de IP Incorreto fornecido pelo usuário."}
        }
        
    url = f"https://api.ip2location.io/?key={API_KEY}&ip={ip}"
    try:
        response = requests.get(url)
        dados = response.json()
        is_proxy = dados.get("is_proxy", False)
        
        usage_type = str(dados.get("usage_type", "Desconhecido")).strip().upper()
        
        # 2. Malha Fina de Segurança (Mantendo o que afrouxamos na última etapa)
        tipos_rejeitados = ["RES", "MOB", "DCH", "VPN", "RSV"]
        
        status = "REJEITADO" if is_proxy or usage_type in tipos_rejeitados else "APROVADO"
            
        return {
            "IP": ip, 
            "Status": status, 
            "Proxy/VPN": "Sim" if is_proxy else "Não", 
            "Tipo": usage_type, 
            "Provedor": dados.get("as", "Desconhecido"),
            "Raw_Data": dados # <--- ENVIANDO O RETORNO JSON COMPLETO AQUI
        }
    except Exception as e:
        return {
            "IP": ip, 
            "Status": "ERRO", 
            "Proxy/VPN": "-", 
            "Tipo": "-", 
            "Provedor": "Falha na API",
            "Raw_Data": {"Erro": str(e)}
        }