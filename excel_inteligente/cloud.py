"""Supabase Auth y PostgREST. Solo clave pública; autorización por JWT y RLS."""
import copy
import time
from uuid import uuid4
from urllib.parse import urlparse
import requests
from .core import MODULES, validate

class CloudError(ValueError):
    pass

class SessionExpired(CloudError):
    pass

class Conflict(CloudError):
    pass

class API:
    def __init__(self, url, key):
        if urlparse(url).scheme != 'https' or not urlparse(url).hostname:
            raise CloudError('La dirección de Supabase debe usar HTTPS.')
        # Nunca usar service_role: ignoraría RLS.
        if key.startswith('sb_secret_'):
            raise CloudError('Configura una clave pública publishable o anon, nunca una clave secreta.')
        if key.count('.') == 2:
            import base64, json
            try:
                claims=json.loads(base64.urlsafe_b64decode(key.split('.')[1]+'=='))
            except (ValueError, UnicodeError):
                raise CloudError('Clave pública inválida.') from None
            if claims.get('role') != 'anon':
                raise CloudError('La clave debe ser anon; no se admite service_role.')
        self.url=url.rstrip('/')
        self.key=key

    def call(self, method, path, token=None, **kwargs):
        headers={'apikey':self.key, 'Content-Type':'application/json'}
        if token: headers['Authorization']='Bearer '+token
        headers.update(kwargs.pop('headers', {}))
        try:
            response=requests.request(method,self.url+path,headers=headers,timeout=20,**kwargs)
        except requests.RequestException:
            raise CloudError('No se pudo conectar. Revisa tu conexión e inténtalo de nuevo; no se confirmó el guardado.') from None
        if response.status_code in (401,403) and token:
            raise SessionExpired('Tu sesión terminó o no tiene permiso. Vuelve a iniciar sesión.')
        if not response.ok:
            if response.status_code==429:
                raise CloudError('Demasiados intentos. Espera unos minutos antes de volver a probar.')
            if response.status_code==409: raise Conflict('Los datos cambiaron. Actualiza la página antes de guardar.')
            # No mostrar cuerpos de respuesta: pueden contener detalles internos.
            raise CloudError('No se pudo completar la operación. Revisa los datos, la confirmación del correo y la configuración del servicio.')
        return response.json() if response.content else None

    def login(self,email,password):
        return self.call('POST','/auth/v1/token?grant_type=password',json={'email':email.strip(),'password':password})

    def signup(self,email,password):
        if len(password)<12: raise CloudError('Usa una contraseña de al menos 12 caracteres.')
        return self.call('POST','/auth/v1/signup',json={'email':email.strip(),'password':password})

    def refresh(self,session):
        if session.get('expires_at',0)>time.time()+60: return session
        return self.call('POST','/auth/v1/token?grant_type=refresh_token',json={'refresh_token':session['refresh_token']})

    def recover(self,email):
        return self.call('POST','/auth/v1/recover',json={'email':email.strip()})

    def verify_recovery(self,email,code):
        return self.call('POST','/auth/v1/verify',json={'email':email.strip(),'token':code.strip(),'type':'recovery'})

    def password(self,token,password):
        if len(password)<12: raise CloudError('Usa una contraseña de al menos 12 caracteres.')
        return self.call('PUT','/auth/v1/user',token,json={'password':password})

    def logout(self,token):
        return self.call('POST','/auth/v1/logout?scope=local',token)

class CloudStore:
    """Un documento por usuario; revisión optimista evita sobrescrituras entre dispositivos."""
    def __init__(self,api,session):
        self.api=api
        self.token=session['access_token']
        self.user_id=session['user']['id']
        self.revision=None
        self.data=None

    def read(self):
        result=self.api.call('GET','/rest/v1/businesses',self.token,
                             params={'owner_id':'eq.'+self.user_id,'select':'data,revision'})
        if not result:
            empty={k:[] for k in MODULES}
            try:
                result=self.api.call('POST','/rest/v1/businesses',self.token,
                    json={'owner_id':self.user_id,'data':empty},headers={'Prefer':'return=representation'})
            except Conflict:
                return self.read()
        self.revision=result[0]['revision']
        self.data=result[0]['data']
        return copy.deepcopy(self.data)

    def save(self,data):
        validate(data)
        result=self.api.call('PATCH','/rest/v1/businesses',self.token,
            params={'owner_id':'eq.'+self.user_id,'revision':'eq.'+str(self.revision)},
            json={'data':data,'revision':self.revision+1},headers={'Prefer':'return=representation'})
        if not result: raise Conflict('Se guardaron cambios desde otro dispositivo. Pulsa Actualizar y vuelve a intentarlo.')
        self.revision=result[0]['revision']
        self.data=copy.deepcopy(data)

    def change(self,module,row=None,delete=None):
        if module not in MODULES: raise CloudError('Módulo inválido.')
        if self.data is None: raise CloudError('Actualiza tus datos antes de guardar.')
        data=copy.deepcopy(self.data)
        if delete:
            data[module]=[r for r in data[module] if r['id']!=delete]
        else:
            row=dict(row,id=row.get('id') or uuid4().hex)
            data[module]=[r for r in data[module] if r['id']!=row['id']]+[row]
        self.save(data)

    def demo(self):
        if any(self.data.values()): raise CloudError('Los ejemplos solo se cargan si tu cuenta no tiene registros.')
        from .sample import example_data
        self.save(example_data())
