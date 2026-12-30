from pathlib import Path
from decouple import config

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = config('SECRET_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = config('DEBUG', default=True, cast=bool)

ALLOWED_HOSTS = ['*']


# Application definition

INSTALLED_APPS = [
    # Djando applications
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Thirs party libraries
    'corsheaders',
    'rest_framework',
    'simple_history',

    # Project apps
    'autenticacion',
    'gasto',
    'tipo_gasto',
    'tipo_condicion_iva',
    'dia_entrega',
    'tipo_factura',
    'categoria',
    'tipo_contenedor',
    'tipo_unidad',
    'tipo_pago',
    'mercado',
    'banco',
    'cliente',
    'factura',
    'producto',
    'lista_precios',
    'proveedor',
    'compra',
    'estado_cheque',
    'cheque',
    'cheque_propio',
    'pago_cliente',
    'pago_factura',
    'cliente_dia_entrega',
    'factura_producto',
    'lista_precios_producto',
    'compra_producto',
    'movimiento_vacio',
    'pago_compra',
    'tipo_venta',
    'provincia',
    'municipio',
    'localidad',
    'reporte',
    'arca',
    'novedad',
    'tutorial',
    'contacto',
    'auditoria',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware', #! Esto es del CORS para poder realizar solicitudes desde React, tiene que estar al principio.
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware', #! Si no coincide la cookie y token, bloquea la solicitud. No llega ni al view. 
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'simple_history.middleware.HistoryRequestMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

AUTH_USER_MODEL = 'autenticacion.Usuario'

#* Piso global: por defecto toda la API exige sesión iniciada.
#  Las vistas públicas (register, login, password reset, etc.) declaran AllowAny explícito.
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

ROOT_URLCONF = 'lahuertabackend.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

#* Define que origenes externos pueden enviar requests con cookies. 
CSRF_TRUSTED_ORIGINS = [
    'http://localhost:3000',
    'http://localhost:8080',
    config('FRONTEND_URL', default='http://localhost:3000'),
]

#* Permite que el navegador pueda leer el cookie de CSRF. Necesario para React, Axios y Fetch.
CSRF_COOKIE_HTTPONLY = False

#* Para que el navegador envíe la cookie CSRF en requests cross-origin (ej. React en :3000 → Django en :8080).
#  SameSite=None permite enviar la cookie en POST desde otro puerto/origen.
#  En desarrollo con HTTP usar Secure=False; en producción con HTTPS usar Secure=True.
CSRF_COOKIE_SAMESITE = config('CSRF_COOKIE_SAMESITE', default='Lax')
CSRF_COOKIE_SECURE = config('CSRF_COOKIE_SECURE', default=False, cast=bool)

#* Configuración CORS - IMPORTANTE: No usar wildcard (*) cuando CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = False  # Deshabilitar wildcard explícitamente
CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    config('FRONTEND_URL', default='http://localhost:3000'),
]

#* Permite al navegador enviar cookies con el request. 
CORS_ALLOW_CREDENTIALS = True 

CORS_ALLOW_HEADERS = [
    'content-type',
    'x-csrftoken',
    'authorization',
]

#* Impide que JS acceda a sessionid y protege contra XSS. 
SESSION_COOKIE_HTTPONLY = True

WSGI_APPLICATION = 'lahuertabackend.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT', default=3306, cast=int),
        # Los datetimes se guardan en hora argentina, no en UTC (DEV-140). Los registros
        # previos se convirtieron con autenticacion/0010_fechas_hora_argentina.
        'TIME_ZONE': 'America/Argentina/Buenos_Aires',
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'America/Argentina/Buenos_Aires'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files (uploaded content, e.g. avatares de usuario)
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Email configuration - SendGrid SMTP para desarrollo y producción
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'

EMAIL_HOST = config('EMAIL_HOST', default='smtp.resend.com')
EMAIL_PORT = 587
EMAIL_USE_TLS = True

EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='resend')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')

DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='La Huerta <no-reply@lahuerta-app.com>')

#TODO URL del frontend para el link de reset (ajusta según tu frontend)
FRONTEND_URL = config('FRONTEND_URL', default='http://localhost:3000')

#* Client ID de OAuth de Google Cloud Console, usado para verificar el id_token del login con Google
GOOGLE_CLIENT_ID = config('GOOGLE_CLIENT_ID', default='')
