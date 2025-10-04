import psycopg2

# Try multiple possible database configurations
configs = [
    'postgresql://argo_user:argo_password@localhost:5432/indian_ocean_argo',
    'postgresql://argo_user:secure_argo_pass@localhost:5432/argo_db',
    'postgresql://argo_user:argo_password@localhost:5432/argo_db',
]

for config in configs:
    try:
        print(f'Trying: {config}')
        conn = psycopg2.connect(config)
        cursor = conn.cursor()
        cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'argo_profiles';")
        columns = [col[0] for col in cursor.fetchall()]
        print('Columns:', columns)
        conn.close()
        break
    except Exception as e:
        print('Error:', e)
        continue
