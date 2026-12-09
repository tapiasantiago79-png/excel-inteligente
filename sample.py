from datetime import date
from .core import MODULES

def example_data():
    today=date.today().isoformat()
    data={k:[] for k in MODULES}
    data['productos']=[dict(id='p1',nombre='Producto de ejemplo',inicial=20,minimo=5)]
    data['ventas']=[dict(id='v1',fecha=today,producto='p1',cantidad=2,precio=1000,costo=600,medio='Efectivo')]
    return data
