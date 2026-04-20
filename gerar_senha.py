"""
Utilitário para gerar hash de senha — NÃO sobe para o GitHub
Execute: python gerar_senha.py
"""
import hashlib

print("=" * 50)
print("  Gerador de Hash de Senha — Protheus Audit")
print("=" * 50)
senha = input("\nDigite a senha desejada: ")
h = hashlib.sha256(senha.encode()).hexdigest()
print(f"\nHash gerado:\n{h}")
print("\nCole no painel do Streamlit Cloud em:")
print("  App → Settings → Secrets")
print("\nFormato do secrets.toml:")
print(f'  [auth]')
print(f'  usuario1 = "{h}"')
print("\n(Você pode adicionar múltiplos usuários)")
