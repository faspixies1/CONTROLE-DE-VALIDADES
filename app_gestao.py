import streamlit as st
import pandas as pd
from datetime import date, timedelta
import os

# --- Configurações Iniciais ---
st.set_page_config(layout="wide", page_title="Gestão de Vencimentos - RH")

# Nome do arquivo de 'banco de dados'
DATA_FILE = 'dados_funcionarios.xlsx'

# --- Funções de Dados ---

def carregar_dados():
    """Carrega os dados do arquivo Excel ou cria um DataFrame vazio."""
    if os.path.exists(DATA_FILE):
        df = pd.read_excel(DATA_FILE)
    else:
        # Cria um DataFrame vazio com as colunas necessárias
        df = pd.DataFrame(columns=[
            'Funcionário', 
            'Tipo_Item', 
            'Data_Ultimo_Registro', 
            'Periodicidade_Dias'
        ])
    return df

def salvar_dados(df):
    """Salva o DataFrame no arquivo Excel."""
    try:
        df.to_excel(DATA_FILE, index=False)
    except Exception as e:
        st.error(f"Erro ao salvar os dados: {e}")

def preparar_dados(df):
    """Calcula a data de vencimento e os dias restantes."""
    if df.empty:
        return df

    # 1. Garantir que as colunas de data sejam do tipo datetime
    df['Data_Ultimo_Registro'] = pd.to_datetime(df['Data_Ultimo_Registro']).dt.date # Converte para date para evitar problemas de fuso/hora
    
    # 2. Calcular a Data_Proximo_Vencimento
    df['Periodicidade_Dias'] = df['Periodicidade_Dias'].astype(int)
    df['Data_Proximo_Vencimento'] = df.apply(
        lambda row: row['Data_Ultimo_Registro'] + timedelta(days=row['Periodicidade_Dias']), 
        axis=1
    )
    
    # 3. Calcular a diferença de dias
    hoje = date.today()
    df['Dias_Para_Vencimento'] = (df['Data_Proximo_Vencimento'] - hoje).apply(lambda x: x.days)
    
    return df

# --- Funções do Dashboard ---

def dashboard_avisos(df):
    """Exibe os cards e tabelas de aviso."""
    st.header("📋 Status de Vencimentos")
    
    # Datas de corte
    dias_vencer_30 = 30
    dias_vencer_60 = 60
    
    # Classificação
    vencidos = df[df['Dias_Para_Vencimento'] < 0]
    a_vencer_30 = df[(df['Dias_Para_Vencimento'] >= 0) & (df['Dias_Para_Vencimento'] <= dias_vencer_30)]
    a_vencer_60 = df[(df['Dias_Para_Vencimento'] > dias_vencer_30) & (df['Dias_Para_Vencimento'] <= dias_vencer_60)]

    # --- Cards de Resumo ---
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("🔴 Vencidos", len(vencidos), "Urgente", delta_color="inverse")
    col2.metric(f"🟠 Próx. 30 dias", len(a_vencer_30), "Ação Imediata", delta_color="off")
    col3.metric(f"🟡 Próx. 60 dias", len(a_vencer_60), "Planejamento", delta_color="off")
    col4.metric("✅ Em dia", len(df) - len(vencidos) - len(a_vencer_30) - len(a_vencer_60), "Bom", delta_color="normal")
    
    st.markdown("---")
    
    # --- Exibição das Tabelas ---
    
    # Vencidos
    st.subheader(f"🔴 Vencidos ({len(vencidos)}):")
    if not vencidos.empty:
        vencidos_display = vencidos.sort_values(by='Dias_Para_Vencimento').copy()
        vencidos_display['Dias_Atraso'] = vencidos_display['Dias_Para_Vencimento'].abs()
        
        # Exibe a tabela dos vencidos com destaque (Cor Vermelha para Atraso)
        st.dataframe(
            vencidos_display[['Funcionário', 'Tipo_Item', 'Data_Proximo_Vencimento', 'Dias_Atraso']].style.background_gradient(
                cmap='Reds', subset=['Dias_Atraso']
            ),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("🎉 Nenhum item vencido encontrado.")
        
    st.markdown("---")

    # A Vencer em 30 dias
    st.subheader(f"🟠 A Vencer (0 a {dias_vencer_30} dias) ({len(a_vencer_30)}):")
    if not a_vencer_30.empty:
        a_vencer_30_display = a_vencer_30.sort_values(by='Dias_Para_Vencimento')
        st.dataframe(
            a_vencer_30_display[['Funcionário', 'Tipo_Item', 'Data_Proximo_Vencimento', 'Dias_Para_Vencimento']],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info(f"✅ Nenhum item a vencer nos próximos {dias_vencer_30} dias.")

def cadastro_form(df):
    """Cria e processa o formulário de cadastro."""
    st.sidebar.header("➕ Novo Cadastro")

    with st.sidebar.form(key='cadastro_form'):
        st.subheader("Registrar Exame/Certificado")
        
        nome = st.text_input("Nome do Funcionário", key='nome_func')
        item = st.text_input("Tipo de Item (Ex: ASO, NR-10, CNH)", key='tipo_item')
        data_registro = st.date_input("Data do Último Exame/Registro", value=date.today(), key='data_reg')
        periodicidade = st.number_input("Periodicidade em Dias (Ex: 365 para anual)", min_value=1, value=365, key='period_dias')
        
        submit_button = st.form_submit_button(label='Cadastrar')

        if submit_button:
            if nome and item and periodicidade > 0:
                # Cria a nova linha de dados
                novo_registro = {
                    'Funcionário': nome,
                    'Tipo_Item': item,
                    'Data_Ultimo_Registro': data_registro,
                    'Periodicidade_Dias': periodicidade
                }
                
                # Adiciona ao DataFrame e salva
                df_novo = pd.concat([df, pd.DataFrame([novo_registro])], ignore_index=True)
                salvar_dados(df_novo)
                st.success(f"Cadastro de {item} para {nome} realizado com sucesso!")
                
                # Recarrega o app para atualizar o dashboard
                st.rerun() 
            else:
                st.error("Por favor, preencha todos os campos obrigatórios.")


# --- Função Principal ---
def main():
    # 1. Carregar os dados existentes
    df_raw = carregar_dados()
    
    # 2. Exibir o formulário de cadastro na barra lateral
    cadastro_form(df_raw.copy()) # Passa uma cópia para o formulário não alterar o df original

    # 3. Preparar os dados para exibição (calculando vencimentos)
    df_dados = preparar_dados(df_raw)
    
    # 4. Exibir o Dashboard
    if not df_dados.empty:
        dashboard_avisos(df_dados)
        
        st.markdown("---")
        st.header("Detalhes Completos dos Registros")
        # Colunas para exibir na tabela geral
        cols_display = ['Funcionário', 'Tipo_Item', 'Data_Ultimo_Registro', 'Periodicidade_Dias', 'Data_Proximo_Vencimento', 'Dias_Para_Vencimento']
        st.dataframe(df_dados[cols_display], use_container_width=True, hide_index=True)
    else:
        st.title("Gestão de Vencimentos - RH")
        st.warning("Nenhum registro encontrado. Use o formulário na barra lateral para começar a cadastrar.")

if __name__ == "__main__":
    main()