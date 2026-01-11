"""
VYUD CRM - Standalone Application
Отдельный продукт для экспертов и фрилансеров
URL: crm.vyud.online
"""

import streamlit as st
from datetime import datetime, timedelta
import pandas as pd
from supabase import create_client, Client
import hashlib

# =====================================================
# КОНФИГУРАЦИЯ
# =====================================================

st.set_page_config(
    page_title="VYUD CRM - Управление клиентами",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS
st.markdown("""
<style>
    .stApp {background-color:#FFFFFF!important}
    [data-testid="stSidebar"] {background-color:#F8F9FA!important; border-right:1px solid #E6E6E6}
    h1,h2,h3,h4,h5,h6,p,li,span,div,label, .stMarkdown {color:#262730!important}
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .lead-card {
        border-left: 4px solid #1976D2;
        padding: 12px;
        border-radius: 8px;
        margin-bottom: 10px;
    }
</style>""", unsafe_allow_html=True)

# =====================================================
# DATABASE & AUTH
# =====================================================

def get_supabase_client() -> Client:
    """Получить клиент Supabase"""
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
        return create_client(url, key)
    except Exception as e:
        st.error(f"Ошибка подключения к БД: {e}")
        return None

def hash_password(password: str) -> str:
    """Хеширование пароля"""
    return hashlib.sha256(password.encode()).hexdigest()

def register_crm_user(supabase: Client, email: str, password: str, name: str = None):
    """Регистрация пользователя CRM"""
    try:
        # Проверка существования
        existing = supabase.table("crm_users").select("email").eq("email", email).execute()
        if existing.data:
            return False, "Email уже зарегистрирован"
        
        # Создание пользователя
        user_data = {
            "email": email,
            "password_hash": hash_password(password),
            "name": name,
            "plan": "trial",  # trial, solo_crm, team_crm
            "credits": 10,  # Бесплатный триал - 10 лидов
            "created_at": datetime.now().isoformat()
        }
        
        supabase.table("crm_users").insert(user_data).execute()
        return True, "Регистрация успешна!"
    
    except Exception as e:
        return False, f"Ошибка регистрации: {e}"

def login_crm_user(supabase: Client, email: str, password: str):
    """Авторизация пользователя CRM"""
    try:
        response = supabase.table("crm_users")\
            .select("*")\
            .eq("email", email)\
            .eq("password_hash", hash_password(password))\
            .execute()
        
        if response.data:
            return True, response.data[0]
        return False, None
    
    except Exception as e:
        st.error(f"Ошибка авторизации: {e}")
        return False, None

def get_user_plan(supabase: Client, email: str):
    """Получить план пользователя"""
    try:
        response = supabase.table("crm_users").select("plan, credits").eq("email", email).execute()
        if response.data:
            return response.data[0]
        return {"plan": "free", "credits": 0}
    except:
        return {"plan": "free", "credits": 0}

# =====================================================
# CRM DATABASE OPERATIONS
# =====================================================

def get_user_leads(supabase: Client, user_email: str):
    """Получить лиды пользователя"""
    try:
        response = supabase.table("crm_leads")\
            .select("*")\
            .eq("owner_email", user_email)\
            .order("created_at", desc=True)\
            .execute()
        return response.data
    except Exception as e:
        st.error(f"Ошибка загрузки лидов: {e}")
        return []

def add_lead(supabase: Client, owner_email: str, lead_data: dict):
    """Добавить лида (с проверкой лимитов)"""
    try:
        # Проверка лимитов
        user_plan = get_user_plan(supabase, owner_email)
        current_leads = len(get_user_leads(supabase, owner_email))
        
        limits = {
            "trial": 10,
            "solo_crm": 100,
            "team_crm": 1000,
            "enterprise": 999999
        }
        
        limit = limits.get(user_plan.get("plan", "trial"), 10)
        
        if current_leads >= limit:
            return False, f"Достигнут лимит лидов ({limit}). Обновите план."
        
        # Добавление лида
        lead_data["owner_email"] = owner_email
        lead_data["created_at"] = datetime.now().isoformat()
        
        supabase.table("crm_leads").insert(lead_data).execute()
        return True, "Лид добавлен!"
    
    except Exception as e:
        return False, f"Ошибка: {e}"

def update_lead_stage(supabase: Client, lead_id: int, owner_email: str, new_stage: str):
    """Обновить стадию лида (с проверкой владельца)"""
    try:
        supabase.table("crm_leads").update({
            "stage": new_stage,
            "last_interaction": datetime.now().isoformat()
        }).eq("id", lead_id).eq("owner_email", owner_email).execute()
        
        return True
    except Exception as e:
        st.error(f"Ошибка обновления: {e}")
        return False

def update_lead(supabase: Client, lead_id: int, owner_email: str, updates: dict):
    """Обновить лида"""
    try:
        updates["updated_at"] = datetime.now().isoformat()
        supabase.table("crm_leads").update(updates)\
            .eq("id", lead_id)\
            .eq("owner_email", owner_email)\
            .execute()
        return True
    except Exception as e:
        st.error(f"Ошибка: {e}")
        return False

def delete_lead(supabase: Client, lead_id: int, owner_email: str):
    """Удалить лида"""
    try:
        supabase.table("crm_leads").delete()\
            .eq("id", lead_id)\
            .eq("owner_email", owner_email)\
            .execute()
        return True
    except Exception as e:
        st.error(f"Ошибка: {e}")
        return False

# =====================================================
# UI COMPONENTS
# =====================================================

def render_pricing_modal():
    """Модалка с тарифами"""
    with st.expander("💳 Тарифные планы", expanded=False):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            ### 🆓 Trial
            **Бесплатно**
            - 10 лидов
            - Базовые фичи
            - 7 дней
            """)
        
        with col2:
            st.markdown("""
            ### 💼 Solo CRM
            **₽990/мес**
            - 100 лидов
            - Email-напоминания
            - Экспорт данных
            - Интеграция с VYUD AI
            """)
            if st.button("Купить Solo CRM", key="buy_solo"):
                st.info("🚧 Интеграция с оплатой в разработке")
        
        with col3:
            st.markdown("""
            ### 👥 Team CRM
            **₽2990/мес**
            - 1000 лидов
            - Мультиюзер
            - API доступ
            - Приоритетная поддержка
            """)
            if st.button("Купить Team CRM", key="buy_team"):
                st.info("🚧 Интеграция с оплатой в разработке")

def render_kanban_board(supabase: Client, leads: list, owner_email: str):
    """Kanban доска"""
    
    STAGES = {
        "lead": {"name": "🎯 Лид", "color": "#E3F2FD"},
        "contacted": {"name": "📞 Контакт", "color": "#FFF3E0"},
        "demo": {"name": "🎬 Встреча", "color": "#F3E5F5"},
        "negotiation": {"name": "💬 Переговоры", "color": "#FFF9C4"},
        "paid": {"name": "✅ Клиент", "color": "#C8E6C9"},
        "lost": {"name": "❌ Потерян", "color": "#FFCDD2"}
    }
    
    # Группировка
    leads_by_stage = {stage: [] for stage in STAGES.keys()}
    for lead in leads:
        stage = lead.get("stage", "lead")
        if stage in leads_by_stage:
            leads_by_stage[stage].append(lead)
    
    # Отрисовка
    cols = st.columns(len(STAGES))
    
    for idx, (stage_key, stage_info) in enumerate(STAGES.items()):
        with cols[idx]:
            count = len(leads_by_stage[stage_key])
            st.markdown(f"### {stage_info['name']}")
            st.caption(f"**{count}** лид(ов)")
            
            for lead in leads_by_stage[stage_key]:
                with st.container():
                    st.markdown(f"""
                    <div class="lead-card" style="background-color:{stage_info['color']};">
                        <strong>{lead.get('name', 'Без имени')}</strong><br>
                        <small>{lead.get('email')}</small><br>
                        <small>💼 {lead.get('company', 'N/A')}</small>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    col1, col2, col3 = st.columns([2, 2, 1])
                    
                    with col1:
                        stages_list = list(STAGES.keys())
                        current_idx = stages_list.index(stage_key)
                        
                        if current_idx < len(stages_list) - 1:
                            next_stage = stages_list[current_idx + 1]
                            if st.button("➡️", key=f"next_{lead['id']}", help="Следующая стадия"):
                                if update_lead_stage(supabase, lead['id'], owner_email, next_stage):
                                    st.rerun()
                    
                    with col2:
                        if st.button("✏️", key=f"edit_{lead['id']}", help="Редактировать"):
                            st.session_state[f'editing_{lead["id"]}'] = True
                            st.rerun()
                    
                    with col3:
                        if st.button("🗑️", key=f"del_{lead['id']}", help="Удалить"):
                            if delete_lead(supabase, lead['id'], owner_email):
                                st.rerun()
                    
                    if st.session_state.get(f'editing_{lead["id"]}', False):
                        render_edit_modal(supabase, lead, owner_email)

def render_edit_modal(supabase: Client, lead: dict, owner_email: str):
    """Модальное окно редактирования"""
    with st.expander(f"Редактирование: {lead['name']}", expanded=True):
        name = st.text_input("Имя", value=lead.get('name', ''), key=f"edit_name_{lead['id']}")
        email = st.text_input("Email", value=lead.get('email', ''), key=f"edit_email_{lead['id']}")
        company = st.text_input("Компания", value=lead.get('company', ''), key=f"edit_company_{lead['id']}")
        phone = st.text_input("Телефон", value=lead.get('phone', ''), key=f"edit_phone_{lead['id']}")
        
        notes = st.text_area("Заметки", value=lead.get('notes', ''), key=f"edit_notes_{lead['id']}")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Сохранить", key=f"save_{lead['id']}"):
                updates = {"name": name, "email": email, "company": company, "phone": phone, "notes": notes}
                if update_lead(supabase, lead['id'], owner_email, updates):
                    st.session_state[f'editing_{lead["id"]}'] = False
                    st.success("✅ Сохранено!")
                    st.rerun()
        
        with col2:
            if st.button("❌ Отмена", key=f"cancel_{lead['id']}"):
                st.session_state[f'editing_{lead["id"]}'] = False
                st.rerun()

def render_add_lead_form(supabase: Client, owner_email: str):
    """Форма добавления лида"""
    with st.expander("➕ Добавить лида", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("Имя *", key="new_lead_name")
            email = st.text_input("Email *", key="new_lead_email")
        
        with col2:
            company = st.text_input("Компания", key="new_lead_company")
            phone = st.text_input("Телефон", key="new_lead_phone")
        
        notes = st.text_area("Заметки", key="new_lead_notes")
        
        if st.button("✅ Добавить лида", type="primary"):
            if not name or not email:
                st.error("⚠️ Имя и Email обязательны!")
            else:
                lead_data = {
                    "name": name,
                    "email": email,
                    "company": company or None,
                    "phone": phone or None,
                    "notes": notes or None,
                    "stage": "lead",
                    "source": "manual"
                }
                
                success, message = add_lead(supabase, owner_email, lead_data)
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

def render_metrics(leads: list, user_plan: dict):
    """Метрики"""
    total_leads = len(leads)
    paid_leads = len([l for l in leads if l.get('stage') == 'paid'])
    conversion_rate = (paid_leads / total_leads * 100) if total_leads > 0 else 0
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Всего лидов", total_leads)
    with col2:
        st.metric("Клиенты", paid_leads)
    with col3:
        st.metric("Конверсия", f"{conversion_rate:.1f}%")
    with col4:
        plan_name = user_plan.get("plan", "trial").upper()
        st.metric("Тариф", plan_name)

# =====================================================
# MAIN APP
# =====================================================

def main():
    """Главная функция приложения"""
    
    # Подключение к БД
    supabase = get_supabase_client()
    if not supabase:
        st.error("🔴 Не удалось подключиться к базе данных")
        return
    
    # Инициализация сессии
    if 'crm_user' not in st.session_state:
        st.session_state['crm_user'] = None
    
    # SIDEBAR
    with st.sidebar:
        st.title("💼 VYUD CRM")
        st.markdown("---")
        
        if st.session_state['crm_user']:
            user_email = st.session_state['crm_user']['email']
            user_plan = get_user_plan(supabase, user_email)
            
            st.success(f"👤 {user_email}")
            st.info(f"📦 План: **{user_plan.get('plan', 'trial').upper()}**")
            
            if st.button("🚪 Выход", use_container_width=True):
                st.session_state['crm_user'] = None
                st.rerun()
            
            st.markdown("---")
            render_pricing_modal()
        else:
            st.info("🔐 Войдите в систему")
    
    # АВТОРИЗАЦИЯ
    if not st.session_state['crm_user']:
        st.title("💼 VYUD CRM")
        st.markdown("### Управление клиентами для экспертов")
        
        tab1, tab2 = st.tabs(["🔑 Вход", "📝 Регистрация"])
        
        with tab1:
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Пароль", type="password", key="login_password")
            
            if st.button("Войти", type="primary"):
                success, user_data = login_crm_user(supabase, email, password)
                if success:
                    st.session_state['crm_user'] = user_data
                    st.rerun()
                else:
                    st.error("❌ Неверный email или пароль")
        
        with tab2:
            name = st.text_input("Имя", key="reg_name")
            email = st.text_input("Email", key="reg_email")
            password = st.text_input("Пароль", type="password", key="reg_password")
            
            if st.button("Создать аккаунт", type="primary"):
                success, message = register_crm_user(supabase, email, password, name)
                if success:
                    st.success(f"✅ {message} Войдите в систему.")
                else:
                    st.error(f"❌ {message}")
        
        # Промо
        st.markdown("---")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("### 🎯\n**10 лидов бесплатно**")
        with col2:
            st.markdown("### 📊\n**Визуальная воронка**")
        with col3:
            st.markdown("### 🔔\n**Email-напоминания**")
    
    # ГЛАВНОЕ ПРИЛОЖЕНИЕ
    else:
        user_email = st.session_state['crm_user']['email']
        user_plan = get_user_plan(supabase, user_email)
        
        st.title("💼 VYUD CRM")
        st.markdown("---")
        
        # Метрики
        leads = get_user_leads(supabase, user_email)
        render_metrics(leads, user_plan)
        st.markdown("---")
        
        # Форма добавления
        render_add_lead_form(supabase, user_email)
        st.markdown("---")
        
        # Kanban
        st.markdown("### 📋 Воронка продаж")
        render_kanban_board(supabase, leads, user_email)

# =====================================================
# RUN
# =====================================================

if __name__ == "__main__":
    main()
