from datetime import date
import pandas as pd
import streamlit as st
from excel_inteligente.core import MODULES, MONEY, QUANTITIES, OPTIONS, cents, sale, stock, cash
from excel_inteligente.cloud import CloudStore, CloudError, SessionExpired
from excel_inteligente.auth_ui import require_account, clear_session
from excel_inteligente.export import workbook

st.set_page_config(page_title='Excel Inteligente',page_icon='📊',layout='wide')
st.markdown("""<style>
.block-container {max-width:1250px;padding-top:2rem;padding-bottom:3rem}
[data-testid="stMetric"] {border:1px solid #8b9fa655;border-radius:14px;padding:16px}
.stButton button,.stDownloadButton button {border-radius:10px;min-height:44px}
@media(max-width:640px){.block-container{padding:1rem}h1{font-size:1.8rem!important}}
</style>""",unsafe_allow_html=True)

def expire():
    clear_session()
    st.rerun()

api,session=require_account()
store=CloudStore(api,session)
try: data=store.read()
except SessionExpired: expire()
except CloudError as e:
    st.error(str(e))
    if st.button('Volver a intentar'): st.rerun()
    if st.button('Volver al inicio de sesión'): expire()
    st.stop()
products={p['id']:p['nombre'] for p in data['productos']}
labels={'ventas':'Ventas','caja':'Caja diaria','movimientos':'Inventario','gastos':'Compras y gastos'}

def go(section): st.session_state['section']=section

def logout():
    try: api.logout(st.session_state['auth']['access_token'])
    except CloudError: pass
    clear_session()
    st.rerun()

with st.sidebar:
    st.title('📊 Excel Inteligente')
    st.caption('MI NEGOCIO')
    st.write(session['user'].get('email','Mi cuenta'))
    section=st.radio('¿Qué quieres gestionar?',['Inicio']+list(labels.values()),key='section',
        format_func=lambda x:{'Inicio':'🏠 Inicio','Ventas':'🧾 Ventas','Caja diaria':'💵 Caja diaria','Inventario':'📦 Inventario','Compras y gastos':'🛒 Compras y gastos'}[x])
    st.divider()
    if st.button('↻ Actualizar mis datos',width='stretch'): st.rerun()
    st.download_button('↓ Descargar mi Excel',workbook(data),'Mi_negocio.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',width='stretch')
    st.caption('El Excel contiene únicamente los registros de tu cuenta.')
    with st.expander('Probar con ejemplos'):
        st.caption('Carga productos y una venta de prueba solo en tu cuenta vacía. Los ejemplos se pueden editar o eliminar.')
        if st.button('Cargar ejemplos',disabled=any(data.values())):
            try: store.demo(); st.rerun()
            except SessionExpired: expire()
            except CloudError as e: st.error(str(e))
    st.divider()
    if st.button('Cerrar sesión',width='stretch'): logout()
    st.caption('Cuenta privada · Moneda USD')
st.title(section)
if 'notice' in st.session_state: st.success(st.session_state.pop('notice'))
def money(n): return f'${n/100:,.2f}'

def editor(module):
    rows=data[module]
    names={r['id']:f"{r.get('fecha','')} · {r.get('nombre',r.get('concepto',products.get(r.get('producto'),'Cuadre')))} · {r['id'][:6]}" for r in rows}
    mode=st.radio('¿Qué quieres hacer?',['Agregar','Editar','Eliminar'],horizontal=True,key='mode_'+module)
    selected=None
    if mode!='Agregar':
        if not rows: st.info('No hay registros disponibles.'); return
        selected=st.selectbox('Selecciona un registro',list(names),format_func=names.get,key='pick_'+module)
    original=next((r for r in rows if r['id']==selected),{})
    if mode=='Eliminar':
        with st.form('delete_'+module+'_'+str(selected)):
            confirm=st.checkbox('Confirmo que deseo eliminar este registro')
            if st.form_submit_button('Eliminar',disabled=False):
                if not confirm: st.warning('Marca la confirmación para eliminar.'); return
                try: store.change(module,delete=selected); st.session_state.notice='Registro eliminado.'; st.rerun()
                except SessionExpired: expire()
                except ValueError as e: st.error(str(e))
        return
    if 'producto' in MODULES[module] and not products:
        st.info('Primero agrega un producto en Inventario → Productos. Luego podrás seleccionarlo aquí.'); return
    with st.form('form_'+module+'_'+str(selected)+'_'+str(st.session_state.get('form_version',0)),clear_on_submit=False):
        values={}
        columns=st.columns(2)
        for i,(key,label) in enumerate(MODULES[module].items()):
            with columns[i%2]:
                old=original.get(key)
                if key in MONEY: values[key]=st.number_input(label+' (USD)',min_value=0.0,max_value=1_000_000_000.0,value=float((old or 0)/100),step=0.01,format='%.2f')
                elif key in QUANTITIES: values[key]=st.number_input(label,min_value=1 if key=='cantidad' else 0,max_value=1000000000,value=int(old if old is not None else (1 if key=='cantidad' else 0)),step=1)
                elif key=='fecha': values[key]=st.date_input(label,value=date.fromisoformat(old) if old else date.today()).isoformat()
                elif key=='producto': values[key]=st.selectbox(label,list(products),index=list(products).index(old) if old in products else 0,format_func=products.get)
                elif key in OPTIONS: values[key]=st.selectbox(label,OPTIONS[key],index=OPTIONS[key].index(old) if old in OPTIONS[key] else 0)
                else: values[key]=st.text_input(label,value=old or '',max_chars=200,placeholder='Ej.: Camiseta azul, reparación, pan artesanal' if key=='nombre' else 'Escribe el detalle').strip()
        if st.form_submit_button('Guardar '+{'productos':'producto','ventas':'venta','gastos':'compra o gasto','caja':'cuadre','movimientos':'movimiento'}[module],type='primary',width='stretch'):
            try:
                values={k:cents(v) if k in MONEY else v for k,v in values.items()}
                if selected: values['id']=selected
                store.change(module,values)
                st.session_state['form_version']=st.session_state.get('form_version',0)+1
                st.session_state.notice='Registro guardado en tu cuenta. Los cálculos se actualizaron.'
                st.rerun()
            except SessionExpired: expire()
            except (ValueError,OverflowError) as e: st.error(str(e))

def table(module):
    result=[]
    for r in data[module]:
        view={'ID':r['id'][:8]}
        for key,label in MODULES[module].items(): view[label]=r[key]/100 if key in MONEY else products.get(r[key],r[key]) if key=='producto' else r[key]
        if module=='ventas': view.update(zip(['Ingresos USD','Costos USD','Ganancia USD'],[v/100 for v in sale(r)]))
        if module=='productos': view['Existencias']=stock(data,r['id']); view['Estado']='Reponer' if view['Existencias']<=r['minimo'] else 'Disponible'
        if module=='caja': view.update(zip(['Esperado USD','Diferencia USD'],[v/100 for v in cash(data,r)]))
        result.append(view)
    if result:
        frame=pd.DataFrame(result)
        configs={c:st.column_config.NumberColumn(c,format='$%.2f') for c in frame.columns if c.endswith('USD') or c in [MODULES[module].get(k) for k in MONEY]}
        st.dataframe(frame,hide_index=True,width='stretch',column_config=configs)
    else: st.info('Todavía no hay registros aquí. Usa el formulario para agregar el primero.')

revenue=sum(sale(r)[0] for r in data['ventas'])
cost=sum(sale(r)[1] for r in data['ventas'])
if section=='Inicio':
    st.write('Así va tu negocio. Los totales incluyen todo tu historial.')
    a,b,c=st.columns(3)
    a.metric('Total vendido',money(revenue)); b.metric('Costo de lo vendido',money(cost)); c.metric('Ganancia bruta',money(revenue-cost))
    st.caption('Ganancia bruta = ventas menos costo de los productos vendidos. Los gastos se muestran por separado.')
    st.subheader('¿Qué quieres hacer hoy?')
    a,b=st.columns(2)
    a.button('🧾 Registrar una venta',on_click=go,args=('Ventas',),width='stretch')
    b.button('📦 Agregar productos o existencias',on_click=go,args=('Inventario',),width='stretch')
    a.button('🛒 Registrar una compra o gasto',on_click=go,args=('Compras y gastos',),width='stretch')
    b.button('💵 Revisar mi caja',on_click=go,args=('Caja diaria',),width='stretch')
    if not products:
        st.info('Empieza aquí: 1. Crea tus productos en Inventario. 2. Registra tus ventas. 3. Revisa el efectivo en Caja diaria. Puedes usar cualquier nombre de producto.')
    else:
        low=[p for p in data['productos'] if stock(data,p['id'])<=p['minimo']]
        if low: st.warning(f'{len(low)} producto(s) necesitan reposición. Revisa Inventario.')
    a,b,c=st.columns(3)
    a.metric('Productos registrados',len(products))
    b.metric('Unidades disponibles',sum(stock(data,p) for p in products))
    c.metric('Por pagar',money(sum(r['importe'] for r in data['gastos'] if r['estado']=='Pendiente')))
    with st.expander('Cómo usar Excel Inteligente'):
        st.markdown('**Inventario:** crea cualquier producto y registra entradas o salidas. Las ventas descuentan stock automáticamente.\n\n**Ventas:** elige el producto, cantidad, precio y costo por unidad.\n\n**Compras y gastos:** registra lo que compras o pagas. Recibir mercancía se registra también como entrada en Inventario.\n\n**Caja diaria:** cuenta el efectivo y compáralo con lo esperado.\n\n**Tu cuenta:** entra con el mismo correo desde otro dispositivo para ver tus datos. Actualiza para ver cambios recientes y cierra sesión si compartes el equipo.')
else:
    module=next(k for k,v in labels.items() if v==section)
    if module=='movimientos':
        st.write('Agrega productos de cualquier tipo y controla cuántas unidades tienes.')
        tab1,tab2=st.tabs(['1 · Productos y existencias','2 · Entradas y salidas'])
        with tab1:
            st.caption('Crea cada producto una sola vez. Existencia inicial = unidades al comenzar tu historial.')
            editor('productos')
            st.subheader('Mis productos'); table('productos')
        with tab2:
            st.caption('Entrada: recibiste unidades. Salida: merma, uso o ajuste. Las ventas ya descuentan unidades; no las repitas aquí.')
            editor('movimientos')
            st.subheader('Mis movimientos'); table('movimientos')
    else:
        descriptions={
            'ventas':'Registra qué vendiste, cuántas unidades y cómo te pagaron. Precio y costo son por unidad.',
            'gastos':'Registra proveedor, concepto, importe y si ya pagaste. Si compras mercancía, agrega también una entrada en Inventario.',
            'caja':'Al finalizar el día, cuenta tu efectivo y registra el cuadre. Solo un cuadre por fecha.'}
        st.write(descriptions[module])
        if module=='ventas' and not products:
            st.info('Antes de tu primera venta necesitas crear un producto. No estás limitado a los ejemplos.')
            st.button('Ir a crear mi producto',on_click=go,args=('Inventario',),type='primary')
        else:
            editor(module)
        with st.expander('Ver mis registros',expanded=True): table(module)
        with st.expander('Cómo se calcula y qué debo tener en cuenta'):
            if module=='caja': st.write('Esperado = fondo inicial + ventas en efectivo + otras entradas − compras y gastos pagados en efectivo − otras salidas. Diferencia = contado − esperado. No repitas los gastos en otras salidas. El fondo inicial se registra cada día y el cuadre se recalcula si cambias operaciones de esa fecha.')
            if module=='gastos': st.write('Los registros pagados en efectivo afectan caja en la fecha registrada. Si pagas después, usa la fecha efectiva del pago. Esta versión no maneja pagos parciales.')
            if module=='ventas': st.write('Ingresos = cantidad × precio. Costos = cantidad × costo unitario. Ganancia bruta = ingresos − costos. Se impiden ventas que dejen stock negativo por fecha.')
