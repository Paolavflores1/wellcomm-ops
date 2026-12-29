# WELLCOMM OPS v8

Aplicación Flask + SQLite para gestión de cuadrillas, despacho, vendedoras y reportes de campo con soporte GPS y zona libre.

## Ejecución local

```bash
pip install -r requirements.txt
python app.py
```

## Producción (Gunicorn)

```bash
gunicorn -w 2 -b 0.0.0.0:5000 app:app
```

## Base de datos

Se crea automáticamente al iniciar en `fibrafield.db` (o en la ruta indicada por `DB_PATH`).
