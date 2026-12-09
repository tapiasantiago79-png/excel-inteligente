"""Pantallas de acceso. Contraseñas enviadas solo a Supabase Auth por HTTPS."""
import os
import time
import streamlit as st
from .cloud import API, CloudError, SessionExpired

def clear_session():
    st.session_state.clear()

def set_session(session):
    # Limpiar formularios y datos de una identidad anterior.
    clear_session()
    session['expires_at']=session.get('expires_at',time.time()+session.get('expires_in',3600))
    st.session_state['auth']=session

def setting(name):
    value=os.environ.get(name)
    if value: return value
    try: return st.secrets.get(name)
    except (FileNotFoundError,st.errors.StreamlitSecretNotFoundError): return None

def require_account():
    url=setting('SUPABASE_URL')
    key=setting('SUPABASE_PUBLISHABLE_KEY')
    if not url or not key:
        st.title('Excel Inteligente')
        st.info('Estamos preparando el acceso privado a tu negocio.')
        st.write('El administrador debe conectar el servicio de cuentas antes de que puedas registrarte. Tus registros no se mostrarán sin iniciar sesión.')
        st.caption('Administrador: consulta CONFIGURAR_CUENTAS.md para completar la configuración.')
        st.stop()
    try: api=API(url,key)
    except CloudError as e: st.error(str(e)); st.stop()
    session=st.session_state.get('auth')
    if session:
        try:
            updated=api.refresh(session)
            updated['expires_at']=updated.get('expires_at',time.time()+updated.get('expires_in',3600))
            st.session_state['auth']=updated
            return api,updated
        except CloudError:
            clear_session()
            st.warning('La sesión terminó o no pudo renovarse. Vuelve a iniciar sesión.')
    st.title('Tu negocio, en orden')
    st.write('Ventas, inventario y caja en un solo lugar. Entra con tu cuenta para continuar desde cualquier dispositivo.')
    st.caption('Cada cuenta tiene sus propios registros. Nadie ve tus datos por tener el enlace.')
    login,signup,recover=st.tabs(['Iniciar sesión','Crear mi cuenta','Recuperar acceso'])
    with login:
        with st.form('login',clear_on_submit=True):
            email=st.text_input('Correo electrónico',autocomplete='email')
            password=st.text_input('Contraseña',type='password',autocomplete='current-password')
            if st.form_submit_button('Entrar a mi negocio',type='primary',width='stretch'):
                try:
                    if not email.strip() or not password: raise CloudError('Completa tu correo y contraseña.')
                    session=api.login(email,password)
                    set_session(session)
                    st.rerun()
                except CloudError: st.error('No pudimos iniciar sesión. Revisa el correo, la contraseña y si ya confirmaste tu correo. Si hiciste muchos intentos, espera unos minutos.')
    with signup:
        st.write('Tu cuenta empezará vacía. Podrás crear productos de cualquier tipo o cargar ejemplos opcionales.')
        with st.form('signup',clear_on_submit=True):
            email=st.text_input('Tu correo',autocomplete='email')
            password=st.text_input('Crea una contraseña',type='password',help='Al menos 12 caracteres.',autocomplete='new-password')
            confirm=st.text_input('Repite la contraseña',type='password',autocomplete='new-password')
            if st.form_submit_button('Crear cuenta',type='primary',width='stretch'):
                try:
                    if not email.strip() or '@' not in email: raise CloudError('Escribe un correo válido.')
                    if password!=confirm: raise CloudError('Las contraseñas no coinciden.')
                    api.signup(email,password)
                    st.success('Si el correo permite el registro, recibirás instrucciones para confirmarlo. Después vuelve a Iniciar sesión. Si ya tienes cuenta, usa Recuperar acceso.')
                except CloudError as e: st.error(str(e))
    with recover:
        st.write('Solicita un código por correo y úsalo aquí para elegir una nueva contraseña.')
        with st.form('recover',clear_on_submit=True):
            email=st.text_input('Correo de tu cuenta')
            if st.form_submit_button('Enviar código'):
                try:
                    if not email.strip() or '@' not in email: raise CloudError('Escribe un correo válido.')
                    api.recover(email)
                    st.success('Si existe una cuenta para ese correo, recibirás un código. Revisa también el correo no deseado.')
                except CloudError as e: st.error(str(e))
        with st.form('reset',clear_on_submit=True):
            email=st.text_input('Correo que recibió el código')
            code=st.text_input('Código de recuperación')
            new=st.text_input('Nueva contraseña',type='password',help='Al menos 12 caracteres.')
            confirm=st.text_input('Repite la nueva contraseña',type='password')
            if st.form_submit_button('Cambiar contraseña'):
                recovery_session=None
                try:
                    if len(new)<12: raise CloudError('Usa una contraseña de al menos 12 caracteres.')
                    if new!=confirm: raise CloudError('Las contraseñas no coinciden.')
                    recovery_session=api.verify_recovery(email,code)
                    api.password(recovery_session['access_token'],new)
                    st.success('Contraseña actualizada. Ya puedes iniciar sesión.')
                except CloudError: st.error('No se pudo cambiar la contraseña. Comprueba el código, que no haya vencido y que las contraseñas coincidan (mínimo 12 caracteres).')
                finally:
                    if recovery_session:
                        try: api.logout(recovery_session['access_token'])
                        except CloudError: pass
    st.stop()
