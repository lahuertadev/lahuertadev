import pytest
from unittest.mock import patch, MagicMock
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_str
from django.utils import timezone
from datetime import datetime, timedelta
from rest_framework.test import APIClient
from rest_framework import status
from autenticacion.models import Usuario
from autenticacion.utils import create_verification_code_for_user


# ==================== FIXTURES ====================

@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def test_user():
    return Usuario.objects.create_user(
        email='testuser@test.com',
        username='testuser',
        password='Testpass123!',
        role=Usuario.EMPLOYEE
    )


@pytest.fixture
def inactive_user():
    user = Usuario.objects.create_user(
        email='inactive@test.com',
        username='inactive',
        password='Testpass123!',
        role=Usuario.EMPLOYEE
    )
    user.is_active = False
    user.save()
    return user


@pytest.fixture
def superuser():
    return Usuario.objects.create_user(
        email='superuser@test.com',
        username='superuser',
        password='Testpass123!',
        role=Usuario.SUPERUSER
    )


@pytest.fixture
def administrator():
    return Usuario.objects.create_user(
        email='administrator@test.com',
        username='administrator',
        password='Testpass123!',
        role=Usuario.ADMINISTRATOR
    )


# ==================== REGISTER VIEW TESTS ====================

@pytest.mark.django_db
def test_register_view_success(api_client):
    """Test de registro exitoso"""
    data = {
        'email': 'newtestuser@test.com',
        'username': 'newtestuser',
        'password': 'Newtestpass123!',
        'password_confirm': 'Newtestpass123!',
        'role': Usuario.EMPLOYEE
    }
    
    response = api_client.post('/api/auth/register/', data)

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data['message'] == 'Usuario registrado exitosamente. Se ha enviado un código de verificación a tu email.'
    assert Usuario.objects.filter(email=data['email']).exists()
    assert 'user' in response.data
    created_user = Usuario.objects.get(email=data['email'])
    assert created_user.is_active is False

@pytest.mark.django_db
def test_register_view_ignores_privileged_role(api_client):
    """El autoregistro nunca puede asignar rol superuser/administrator, aunque se envíe en el body"""
    data = {
        'email': 'wannabe-superuser@test.com',
        'username': 'wannabesuperuser',
        'password': 'Newtestpass123!',
        'password_confirm': 'Newtestpass123!',
        'role': Usuario.SUPERUSER
    }

    response = api_client.post('/api/auth/register/', data)

    assert response.status_code == status.HTTP_201_CREATED
    created_user = Usuario.objects.get(email=data['email'])
    assert created_user.role == Usuario.EMPLOYEE
    assert created_user.is_active is False

@pytest.mark.django_db
def test_register_view_duplicate_email(api_client, test_user):
    """Test de registro con email duplicado"""
    data = {
        'email': 'testuser@test.com',  # Email ya existe
        'username': 'differentuser',
        'password': 'Newtestpass123!',
        'password_confirm': 'Newtestpass123!',
        'role': Usuario.EMPLOYEE
    }
    
    response = api_client.post('/api/auth/register/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'email' in response.data

@pytest.mark.django_db
def test_register_view_duplicate_username(api_client, test_user):
    """Test de registro con username duplicado"""
    data = {
        'email': 'different@test.com',
        'username': 'testuser',  # Username ya existe
        'password': 'Newtestpass123!',
        'password_confirm': 'Newtestpass123!',
        'role': Usuario.EMPLOYEE
    }
    
    response = api_client.post('/api/auth/register/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'username' in response.data

@pytest.mark.django_db
def test_register_view_weak_password(api_client):
    """Test de registro con contraseña débil"""
    data = {
        'email': 'newuser@test.com',
        'username': 'newuser',
        'password': 'weak', 
        'password_confirm': 'weak',
        'role': Usuario.EMPLOYEE
    }
    
    response = api_client.post('/api/auth/register/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'password' in response.data

@pytest.mark.django_db
def test_register_view_password_mismatch(api_client):
    """Test de registro con contraseñas que no coinciden"""
    data = {
        'email': 'newuser@test.com',
        'username': 'newuser',
        'password': 'Newtestpass123!',
        'password_confirm': 'Differentpass123!',
        'role': Usuario.EMPLOYEE
    }
    
    response = api_client.post('/api/auth/register/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'password' in response.data

@pytest.mark.django_db
def test_register_view_missing_fields(api_client):
    """Test de registro con campos faltantes"""
    data = {
        'email': 'newuser@test.com',
    }
    
    response = api_client.post('/api/auth/register/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== LOGIN VIEW TESTS ====================

@pytest.mark.django_db
def test_login_view_success(api_client, test_user):
    """Test de login exitoso"""
    data = {
        'email': 'testuser@test.com',
        'password': 'Testpass123!'
    }
    
    response = api_client.post('/api/auth/login/', data)
    
    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Login exitoso'
    assert 'user' in response.data
    assert response.data['user']['email'] == 'testuser@test.com'

@pytest.mark.django_db
def test_login_view_invalid_credentials(api_client, test_user):
    data = {
        'email': 'testuser@test.com',
        'password': 'WrongPassword123!'
    }

    response = api_client.post('/api/auth/login/', data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'non_field_errors' in response.data
    assert response.data['non_field_errors'][0] == 'Credenciales inválidas.'

@pytest.mark.django_db
def test_login_view_inactive_user(api_client, inactive_user):
    data = {
        'email': 'inactive@test.com',
        'password': 'Testpass123!'
    }

    response = api_client.post('/api/auth/login/', data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'non_field_errors' in response.data
    assert response.data['non_field_errors'][0] == 'Credenciales inválidas.'

@pytest.mark.django_db
def test_login_view_nonexistent_email(api_client):
    data = {
        'email': 'nonexistent@test.com',
        'password': 'Testpass123!'
    }

    response = api_client.post('/api/auth/login/', data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'non_field_errors' in response.data
    assert response.data['non_field_errors'][0] == 'Credenciales inválidas.'

@pytest.mark.django_db
def test_login_view_missing_fields(api_client):
    """Test de login con campos faltantes"""
    data = {
        'email': 'testuser@test.com'
    }
    
    response = api_client.post('/api/auth/login/', data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== GOOGLE LOGIN VIEW TESTS ====================

def _google_idinfo(email, email_verified=True, given_name='Google', family_name='User'):
    return {
        'email': email,
        'email_verified': email_verified,
        'given_name': given_name,
        'family_name': family_name,
    }

@pytest.mark.django_db
@patch('autenticacion.views.verify_google_credential')
def test_google_login_view_creates_pending_user(mock_verify, api_client):
    """Un email de Google sin usuario existente crea uno nuevo, pendiente de aprobación, sin loguearlo"""
    mock_verify.return_value = _google_idinfo('nuevo-google@test.com')

    response = api_client.post('/api/auth/google-login/', {'credential': 'fake-token'})

    assert response.status_code == status.HTTP_201_CREATED
    assert 'pendiente de aprobación' in response.data['message']
    created_user = Usuario.objects.get(email='nuevo-google@test.com')
    assert created_user.auth_provider == Usuario.GOOGLE
    assert created_user.is_active is False
    assert created_user.email_verified is True
    assert '_auth_user_id' not in api_client.session

@pytest.mark.django_db
@patch('autenticacion.views.verify_google_credential')
def test_google_login_view_active_existing_user_logs_in(mock_verify, api_client, test_user):
    mock_verify.return_value = _google_idinfo(test_user.email)

    response = api_client.post('/api/auth/google-login/', {'credential': 'fake-token'})

    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Login exitoso'
    assert response.data['user']['email'] == test_user.email

@pytest.mark.django_db
@patch('autenticacion.views.verify_google_credential')
def test_google_login_view_pending_existing_user_is_rejected(mock_verify, api_client, inactive_user):
    """
    Usuario ya registrado pero todavía no aprobado (approved_at=None): no debe
    loguearlo, con el mismo mensaje genérico que usa LoginView para no revelar
    el motivo puntual (evita confirmarle a quien sea dueño de ese email que la
    cuenta existe y está pendiente).
    """
    mock_verify.return_value = _google_idinfo(inactive_user.email)

    response = api_client.post('/api/auth/google-login/', {'credential': 'fake-token'})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.data['detail'] == 'Credenciales inválidas'

@pytest.mark.django_db
@patch('autenticacion.views.verify_google_credential')
def test_google_login_view_disabled_existing_user_is_rejected(mock_verify, api_client, inactive_user):
    """Usuario ya revisado y deshabilitado (approved_at seteado): mismo mensaje genérico que el caso pendiente"""
    inactive_user.approved_at = timezone.now()
    inactive_user.save()
    mock_verify.return_value = _google_idinfo(inactive_user.email)

    response = api_client.post('/api/auth/google-login/', {'credential': 'fake-token'})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.data['detail'] == 'Credenciales inválidas'

@pytest.mark.django_db
@patch('autenticacion.views.verify_google_credential')
def test_google_login_view_invalid_token(mock_verify, api_client):
    mock_verify.return_value = None

    response = api_client.post('/api/auth/google-login/', {'credential': 'fake-token'})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED

@pytest.mark.django_db
@patch('autenticacion.views.verify_google_credential')
def test_google_login_view_email_not_verified_by_google(mock_verify, api_client):
    mock_verify.return_value = _google_idinfo('sinverificar@test.com', email_verified=False)

    response = api_client.post('/api/auth/google-login/', {'credential': 'fake-token'})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert not Usuario.objects.filter(email='sinverificar@test.com').exists()

@pytest.mark.django_db
def test_google_login_view_missing_credential(api_client):
    response = api_client.post('/api/auth/google-login/', {})

    assert response.status_code == status.HTTP_400_BAD_REQUEST

@pytest.mark.django_db
@patch('autenticacion.views.verify_google_credential')
def test_google_login_view_returns_500_on_unexpected_error(mock_verify, api_client):
    """
    Un error inesperado (ej. de red al verificar el token contra Google) no debe
    propagarse sin control: la vista lo captura y devuelve 500.
    """
    mock_verify.side_effect = Exception('boom')

    response = api_client.post('/api/auth/google-login/', {'credential': 'fake-token'})

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al iniciar sesión con Google.'


# ==================== LOGOUT VIEW TESTS ====================
@pytest.mark.django_db
def test_logout_view_success(api_client, test_user):
    """
    Logout exitoso cuando el usuario está autenticado
    """
    api_client.force_authenticate(user=test_user)

    response = api_client.post('/api/auth/logout/')

    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Cierre de sesión exitoso'

@pytest.mark.django_db
def test_logout_view_unauthorized(api_client):
    """
    Logout sin estar autenticado debe devolver 403
    """
    response = api_client.post('/api/auth/logout/')

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_logout_invalidates_session(api_client, test_user):
    """
    Después del logout, el usuario ya no está autenticado
    """
    api_client.force_authenticate(user=test_user)

    response = api_client.post('/api/auth/logout/')
    assert response.status_code == status.HTTP_200_OK

    new_client = APIClient()

    response = new_client.post('/api/auth/logout/')
    assert response.status_code == status.HTTP_403_FORBIDDEN


# ==================== CURRENT USER (ME) VIEW TESTS ====================

@pytest.mark.django_db
def test_me_view_success(api_client, test_user):
    """
    GET /auth/me/ con usuario autenticado devuelve 200 e id, email, role.
    No crea sesión, solo la verifica.
    """
    api_client.force_authenticate(user=test_user)

    response = api_client.get('/api/auth/me/')

    assert response.status_code == status.HTTP_200_OK
    assert response.data['id'] == test_user.id
    assert response.data['email'] == test_user.email
    assert response.data['role'] == test_user.role

@pytest.mark.django_db
def test_me_view_unauthorized(api_client):
    """
    GET /auth/me/ sin estar autenticado devuelve 403.
    """
    response = api_client.get('/api/auth/me/')

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_me_view_returns_only_expected_fields(api_client, test_user):
    """
    GET /auth/me/ devuelve id, email, username, first_name, last_name, role,
    date_joined y los campos de perfil extendido (birth_date, address, phone, avatar).
    """
    api_client.force_authenticate(user=test_user)

    response = api_client.get('/api/auth/me/')

    assert response.status_code == status.HTTP_200_OK
    assert set(response.data.keys()) == {
        'id', 'email', 'username', 'first_name', 'last_name', 'role',
        'date_joined', 'birth_date', 'address', 'phone', 'avatar',
    }
    assert response.data['username'] == test_user.username
    assert response.data['avatar'] is None

@pytest.mark.django_db
def test_me_view_patch_success(api_client, test_user):
    """
    PATCH /auth/me/ actualiza los datos personales del propio usuario.
    """
    api_client.force_authenticate(user=test_user)

    response = api_client.patch('/api/auth/me/', {
        'first_name': 'Nuevo',
        'last_name': 'Apellido',
        'birth_date': '1990-05-20',
        'address': 'Calle Falsa 123',
        'phone': '+54 9 11 1234-5678',
    })

    assert response.status_code == status.HTTP_200_OK
    assert response.data['first_name'] == 'Nuevo'
    assert response.data['last_name'] == 'Apellido'
    assert response.data['birth_date'] == '1990-05-20'
    assert response.data['address'] == 'Calle Falsa 123'
    assert response.data['phone'] == '+54 9 11 1234-5678'

    test_user.refresh_from_db()
    assert test_user.first_name == 'Nuevo'
    assert test_user.address == 'Calle Falsa 123'

@pytest.mark.django_db
def test_me_view_patch_partial(api_client, test_user):
    """
    PATCH /auth/me/ admite actualización parcial (solo algunos campos).
    """
    api_client.force_authenticate(user=test_user)

    response = api_client.patch('/api/auth/me/', {'phone': '11-2222-3333'})

    assert response.status_code == status.HTTP_200_OK
    assert response.data['phone'] == '11-2222-3333'

@pytest.mark.django_db
def test_me_view_patch_unauthorized(api_client):
    """
    PATCH /auth/me/ sin estar autenticado devuelve 403.
    """
    response = api_client.patch('/api/auth/me/', {'first_name': 'Nuevo'})

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_me_view_patch_cannot_change_role(api_client, test_user):
    """
    PATCH /auth/me/ ignora campos no permitidos como role (self-service, no admin).
    """
    api_client.force_authenticate(user=test_user)

    response = api_client.patch('/api/auth/me/', {'role': Usuario.SUPERUSER})

    assert response.status_code == status.HTTP_200_OK
    test_user.refresh_from_db()
    assert test_user.role == Usuario.EMPLOYEE

@pytest.mark.django_db
@patch('autenticacion.views.ProfileSerializer')
def test_me_view_get_returns_500_on_unexpected_error(mock_serializer, api_client, test_user):
    """
    GET /auth/me/ devuelve 500 si ocurre un error inesperado al armar el perfil.
    """
    mock_serializer.side_effect = Exception('boom')
    api_client.force_authenticate(user=test_user)

    response = api_client.get('/api/auth/me/')

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al obtener el perfil.'

@pytest.mark.django_db
@patch('autenticacion.views.UserRepository')
def test_me_view_patch_returns_500_on_unexpected_error(mock_repository_class, api_client, test_user):
    """
    PATCH /auth/me/ devuelve 500 si el repository falla inesperadamente.
    """
    mock_repository_class.return_value.update_profile.side_effect = Exception('boom')
    api_client.force_authenticate(user=test_user)

    response = api_client.patch('/api/auth/me/', {'first_name': 'Nuevo'})

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al actualizar el perfil.'


# ==================== AVATAR UPLOAD VIEW TESTS ====================

@pytest.mark.django_db
def test_avatar_upload_success(api_client, test_user):
    """
    POST /auth/me/avatar/ con una imagen válida actualiza el avatar del usuario.
    """
    from io import BytesIO
    from PIL import Image
    from django.core.files.uploadedfile import SimpleUploadedFile

    api_client.force_authenticate(user=test_user)

    buffer = BytesIO()
    Image.new('RGB', (10, 10)).save(buffer, format='PNG')
    buffer.seek(0)
    avatar = SimpleUploadedFile('avatar.png', buffer.read(), content_type='image/png')

    response = api_client.post('/api/auth/me/avatar/', {'avatar': avatar}, format='multipart')

    assert response.status_code == status.HTTP_200_OK
    assert response.data['avatar'] is not None

    test_user.refresh_from_db()
    assert bool(test_user.avatar)
    test_user.avatar.delete(save=False)

@pytest.mark.django_db
def test_avatar_upload_unauthorized(api_client):
    """
    POST /auth/me/avatar/ sin estar autenticado devuelve 403.
    """
    response = api_client.post('/api/auth/me/avatar/', {}, format='multipart')

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_avatar_upload_missing_file(api_client, test_user):
    """
    POST /auth/me/avatar/ sin archivo devuelve 400.
    """
    api_client.force_authenticate(user=test_user)

    response = api_client.post('/api/auth/me/avatar/', {}, format='multipart')

    assert response.status_code == status.HTTP_400_BAD_REQUEST

@pytest.mark.django_db
@patch('autenticacion.views.UserRepository')
def test_avatar_upload_returns_500_on_unexpected_error(mock_repository_class, api_client, test_user):
    """
    POST /auth/me/avatar/ devuelve 500 si el repository falla inesperadamente al guardar.
    """
    from io import BytesIO
    from PIL import Image
    from django.core.files.uploadedfile import SimpleUploadedFile

    mock_repository_class.return_value.set_avatar.side_effect = Exception('boom')
    api_client.force_authenticate(user=test_user)

    buffer = BytesIO()
    Image.new('RGB', (10, 10)).save(buffer, format='PNG')
    buffer.seek(0)
    avatar = SimpleUploadedFile('avatar.png', buffer.read(), content_type='image/png')

    response = api_client.post('/api/auth/me/avatar/', {'avatar': avatar}, format='multipart')

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al subir la foto de perfil.'


# ==================== CELEBRATIONS VIEW TESTS ====================

@pytest.mark.django_db
def test_celebrations_view_unauthorized(api_client):
    """
    GET /auth/celebrations/ sin estar autenticado devuelve 403.
    """
    response = api_client.get('/api/auth/celebrations/')

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_celebrations_view_returns_todays_birthday(api_client, test_user):
    """
    GET /auth/celebrations/ incluye a un usuario cuyo cumpleaños es hoy.
    """
    today = timezone.localdate()
    test_user.birth_date = today.replace(year=today.year - 25)
    test_user.save()
    api_client.force_authenticate(user=test_user)

    response = api_client.get('/api/auth/celebrations/')

    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1
    assert response.data[0]['type'] == 'birthday'
    assert response.data[0]['days_until'] == 0
    assert response.data[0]['user_id'] == test_user.id

@pytest.mark.django_db
def test_celebrations_view_visible_to_any_authenticated_role(api_client, administrator):
    """
    GET /auth/celebrations/ no requiere un rol específico: cualquier usuario
    autenticado puede verlo (a diferencia de la gestión de usuarios).
    """
    today = timezone.localdate()
    administrator.birth_date = today.replace(year=today.year - 40)
    administrator.save()
    api_client.force_authenticate(user=administrator)

    response = api_client.get('/api/auth/celebrations/')

    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1

@pytest.mark.django_db
def test_celebrations_view_excludes_inactive_users(api_client, test_user, inactive_user):
    """
    GET /auth/celebrations/ no incluye a usuarios deshabilitados, aunque
    cumplan años hoy.
    """
    today = timezone.localdate()
    inactive_user.birth_date = today
    inactive_user.save()
    api_client.force_authenticate(user=test_user)

    response = api_client.get('/api/auth/celebrations/')

    assert response.status_code == status.HTTP_200_OK
    assert response.data == []

@pytest.mark.django_db
@patch('autenticacion.views.UserRepository')
def test_celebrations_view_returns_500_on_unexpected_error(mock_repository_class, api_client, test_user):
    """
    GET /auth/celebrations/ devuelve 500 si el repository falla inesperadamente.
    """
    mock_repository_class.return_value.get_active_users.side_effect = Exception('boom')
    api_client.force_authenticate(user=test_user)

    response = api_client.get('/api/auth/celebrations/')

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al obtener los próximos cumpleaños y aniversarios.'


# ==================== EMAIL VERIFICATION (VERIFY-EMAIL) VIEW TESTS ====================

@pytest.mark.django_db
@patch('autenticacion.views.send_new_user_pending_approval_email')
def test_verify_email_success(mock_send_email, api_client, test_user):
    """
    POST /auth/verify-email/ con email y código válidos verifica el email.
    """
    code = create_verification_code_for_user(test_user)
    data = {'email': test_user.email, 'code': code}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Email verificado exitosamente. Tu cuenta está pendiente de aprobación de un administrador.'
    test_user.refresh_from_db()
    assert test_user.email_verified is True
    assert test_user.email_verification_code is None
    mock_send_email.assert_called_once()

@pytest.mark.django_db
@patch('autenticacion.views.send_new_user_pending_approval_email')
def test_verify_email_pending_approval_user_can_verify(mock_send_email, api_client):
    """
    Un usuario recién registrado (is_active=False, pendiente de aprobación) debe
    poder verificar su email igual: la verificación ocurre antes de la aprobación.
    """
    pending_user = Usuario.objects.create_user(
        email='pending@test.com',
        username='pendinguser',
        password='Testpass123!',
        role=Usuario.EMPLOYEE,
        is_active=False
    )
    code = create_verification_code_for_user(pending_user)
    data = {'email': pending_user.email, 'code': code}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_200_OK
    pending_user.refresh_from_db()
    assert pending_user.email_verified is True
    assert pending_user.is_active is False
    mock_send_email.assert_called_once()

@pytest.mark.django_db
@patch('autenticacion.views.send_new_user_pending_approval_email')
def test_verify_email_notifies_superusers(mock_send_email, api_client, superuser):
    """
    Al verificar el email, se notifica por email a los superusuarios activos
    para que revisen y aprueben al usuario nuevo.
    """
    pending_user = Usuario.objects.create_user(
        email='pending2@test.com',
        username='pendinguser2',
        password='Testpass123!',
        role=Usuario.EMPLOYEE,
        is_active=False
    )
    code = create_verification_code_for_user(pending_user)
    data = {'email': pending_user.email, 'code': code}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_200_OK
    called_user, called_emails = mock_send_email.call_args[0]
    assert called_user.email == pending_user.email
    assert called_emails == [superuser.email]

@pytest.mark.django_db
@patch('autenticacion.views.send_new_user_pending_approval_email')
def test_verify_email_already_verified_does_not_renotify(mock_send_email, api_client, test_user):
    """
    Si el email ya estaba verificado, no se vuelve a notificar a los superusuarios.
    """
    test_user.email_verified = True
    test_user.save()
    code = create_verification_code_for_user(test_user)
    data = {'email': test_user.email, 'code': code}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_200_OK
    mock_send_email.assert_not_called()

@pytest.mark.django_db
def test_verify_email_user_not_found(api_client):
    """
    POST /auth/verify-email/ con email que no existe devuelve 404.
    """
    data = {'email': 'noexiste@test.com', 'code': '123456'}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.data['detail'] == 'Usuario no encontrado.'

@pytest.mark.django_db
def test_verify_email_already_verified(api_client, test_user):
    """
    POST /auth/verify-email/ cuando el email ya está verificado devuelve 200 y mensaje.
    """
    test_user.email_verified = True
    test_user.save()
    code = create_verification_code_for_user(test_user)
    data = {'email': test_user.email, 'code': code}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'El email ya está verificado.'

@pytest.mark.django_db
def test_verify_email_invalid_code(api_client, test_user):
    """
    POST /auth/verify-email/ con código incorrecto devuelve 400.
    """
    create_verification_code_for_user(test_user)
    data = {'email': test_user.email, 'code': '000000'}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.data['detail'] == 'Código de verificación inválido.'

@pytest.mark.django_db
def test_verify_email_expired_code(api_client, test_user):
    """
    POST /auth/verify-email/ con código expirado devuelve 400.
    """
    create_verification_code_for_user(test_user)
    test_user.email_verification_code_expires = timezone.now() - timedelta(hours=1)
    test_user.save()
    data = {'email': test_user.email, 'code': test_user.email_verification_code}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.data['detail'] == 'Código de verificación expirado. Solicita uno nuevo.'

@pytest.mark.django_db
def test_verify_email_invalid_serializer_missing_fields(api_client):
    """
    POST /auth/verify-email/ sin email o código devuelve 400.
    """
    response = api_client.post('/api/auth/verify-email/', {})

    assert response.status_code == status.HTTP_400_BAD_REQUEST

@pytest.mark.django_db
def test_verify_email_invalid_serializer_code_not_numeric(api_client, test_user):
    """
    POST /auth/verify-email/ con código no numérico devuelve 400.
    """
    data = {'email': test_user.email, 'code': 'abc123'}

    response = api_client.post('/api/auth/verify-email/', data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'code' in response.data


# ==================== RESEND VERIFICATION CODE VIEW TESTS ====================

@pytest.mark.django_db
@patch('autenticacion.views.send_welcome_email_with_verification_code')
def test_resend_verification_code_success(mock_send_email, api_client, test_user):
    """
    POST /auth/resend-verification-code/ con email de usuario no verificado reenvía el código.
    """
    data = {'email': test_user.email}

    response = api_client.post('/api/auth/resend-verification-code/', data)

    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Se ha enviado un nuevo código de verificación a tu email.'
    mock_send_email.assert_called_once()

@pytest.mark.django_db
@patch('autenticacion.views.send_welcome_email_with_verification_code')
def test_resend_verification_code_user_not_found(mock_send_email, api_client):
    """
    POST /auth/resend-verification-code/ con email que no existe retorna 200 (por seguridad).
    """
    data = {'email': 'noexiste@test.com'}

    response = api_client.post('/api/auth/resend-verification-code/', data)

    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Si el email existe y no está verificado, se ha enviado un nuevo código de verificación.'
    mock_send_email.assert_not_called()

@pytest.mark.django_db
@patch('autenticacion.views.send_welcome_email_with_verification_code')
def test_resend_verification_code_already_verified(mock_send_email, api_client, test_user):
    """
    POST /auth/resend-verification-code/ cuando el email ya está verificado devuelve 200 y no envía email.
    """
    test_user.email_verified = True
    test_user.save()
    data = {'email': test_user.email}

    response = api_client.post('/api/auth/resend-verification-code/', data)

    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'El email ya está verificado.'
    mock_send_email.assert_not_called()

@pytest.mark.django_db
@patch('autenticacion.views.send_welcome_email_with_verification_code')
def test_resend_verification_code_pending_approval_user(mock_send_email, api_client):
    """
    Un usuario recién registrado (is_active=False, pendiente de aprobación) debe
    poder reenviar su código de verificación igual.
    """
    pending_user = Usuario.objects.create_user(
        email='pendingresend@test.com',
        username='pendingresend',
        password='Testpass123!',
        role=Usuario.EMPLOYEE,
        is_active=False
    )
    data = {'email': pending_user.email}

    response = api_client.post('/api/auth/resend-verification-code/', data)

    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Se ha enviado un nuevo código de verificación a tu email.'
    mock_send_email.assert_called_once()

@pytest.mark.django_db
def test_resend_verification_code_invalid_email(api_client):
    """
    POST /auth/resend-verification-code/ con email inválido devuelve 400.
    """
    data = {'email': 'invalid-email'}

    response = api_client.post('/api/auth/resend-verification-code/', data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'email' in response.data

@pytest.mark.django_db
def test_resend_verification_code_missing_email(api_client):
    """
    POST /auth/resend-verification-code/ sin email devuelve 400.
    """
    response = api_client.post('/api/auth/resend-verification-code/', {})

    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== PASSWORD RESET REQUEST VIEW TESTS ====================

@pytest.mark.django_db
@patch('autenticacion.views.send_password_reset_email')
def test_password_reset_request_success(mock_send_email, api_client, test_user):
    """Test de solicitud de reset exitosa"""
    data = {
        'email': 'testuser@test.com'
    }
    
    response = api_client.post('/api/auth/password-reset/', data)
    
    assert response.status_code == status.HTTP_200_OK
    assert 'message' in response.data
    mock_send_email.assert_called_once()

@pytest.mark.django_db
@patch('autenticacion.views.send_password_reset_email')
def test_password_reset_request_nonexistent_email(mock_send_email, api_client):
    """Test de solicitud de reset con email que no existe (por seguridad retorna éxito)"""
    data = {
        'email': 'nonexistent@test.com'
    }
    
    response = api_client.post('/api/auth/password-reset/', data)
    
    assert response.status_code == status.HTTP_200_OK
    assert 'message' in response.data
    mock_send_email.assert_not_called()

@pytest.mark.django_db
def test_password_reset_request_invalid_email(api_client):
    """Test de solicitud de reset con email inválido"""
    data = {
        'email': 'invalid-email'
    }
    
    response = api_client.post('/api/auth/password-reset/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'email' in response.data

@pytest.mark.django_db
def test_password_reset_request_missing_email(api_client):
    """Test de solicitud de reset sin email"""
    data = {}
    
    response = api_client.post('/api/auth/password-reset/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== PASSWORD RESET CONFIRM VIEW TESTS ====================

@pytest.mark.django_db
def test_password_reset_confirm_success(api_client, test_user):
    """Test de confirmación de reset exitosa"""
    uid = urlsafe_base64_encode(force_str(test_user.pk).encode())
    token = default_token_generator.make_token(test_user)
    
    data = {
        'uid': uid,
        'token': token,
        'new_password': 'NewPassword123!',
        'new_password_confirm': 'NewPassword123!'
    }
    
    response = api_client.post('/api/auth/password-reset-confirm/', data)
    
    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Contraseña restablecida exitosamente.'
    
    # Verificar que la contraseña cambió
    test_user.refresh_from_db()
    assert test_user.check_password('NewPassword123!')

@pytest.mark.django_db
def test_password_reset_confirm_invalid_token(api_client, test_user):
    """Test de confirmación con token inválido"""
    uid = urlsafe_base64_encode(force_str(test_user.pk).encode())
    
    data = {
        'uid': uid,
        'token': 'invalid-token',
        'new_password': 'NewPassword123!',
        'new_password_confirm': 'NewPassword123!'
    }
    
    response = api_client.post('/api/auth/password-reset-confirm/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.data['detail'] == 'Token inválido o expirado.'

@pytest.mark.django_db
def test_password_reset_confirm_invalid_uid(api_client):
    """Test de confirmación con uid inválido"""
    data = {
        'uid': 'invalid-uid',
        'token': 'some-token',
        'new_password': 'NewPassword123!',
        'new_password_confirm': 'NewPassword123!'
    }
    
    response = api_client.post('/api/auth/password-reset-confirm/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST

@pytest.mark.django_db
def test_password_reset_confirm_weak_password(api_client, test_user):
    """Test de confirmación con contraseña débil"""
    uid = urlsafe_base64_encode(force_str(test_user.pk).encode())
    token = default_token_generator.make_token(test_user)
    
    data = {
        'uid': uid,
        'token': token,
        'new_password': 'weak',
        'new_password_confirm': 'weak'
    }
    
    response = api_client.post('/api/auth/password-reset-confirm/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'new_password' in response.data

@pytest.mark.django_db
def test_password_reset_confirm_password_mismatch(api_client, test_user):
    """Test de confirmación con contraseñas que no coinciden"""
    uid = urlsafe_base64_encode(force_str(test_user.pk).encode())
    token = default_token_generator.make_token(test_user)
    
    data = {
        'uid': uid,
        'token': token,
        'new_password': 'NewPassword123!',
        'new_password_confirm': 'DifferentPassword123!'
    }
    
    response = api_client.post('/api/auth/password-reset-confirm/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'new_password' in response.data

@pytest.mark.django_db
def test_password_reset_confirm_missing_fields(api_client):
    """Test de confirmación con campos faltantes"""
    data = {
        'uid': 'some-uid',
    }
    
    response = api_client.post('/api/auth/password-reset-confirm/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== PASSWORD CHANGE VIEW TESTS ====================

@pytest.mark.django_db
def test_password_change_success(api_client, test_user):
    """Test de cambio de contraseña exitoso"""
    api_client.force_authenticate(user=test_user)
    
    data = {
        'old_password': 'Testpass123!',
        'new_password': 'NewPassword123!',
        'new_password_confirm': 'NewPassword123!'
    }
    
    response = api_client.post('/api/auth/password-change/', data)
    
    assert response.status_code == status.HTTP_200_OK
    assert response.data['message'] == 'Contraseña cambiada exitosamente.'
    
    test_user.refresh_from_db()
    assert test_user.check_password('NewPassword123!')

@pytest.mark.django_db
def test_password_change_unauthorized(api_client):
    """Test de cambio de contraseña sin autenticación"""
    data = {
            'old_password': 'OldPassword123!',
            'new_password': 'NewPassword123!',
            'new_password_confirm': 'NewPassword123!'
        }

    response = api_client.post('/api/auth/password-change/', data)

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_password_change_wrong_old_password(api_client, test_user):
    """Test de cambio de contraseña con contraseña actual incorrecta"""
    api_client.force_authenticate(user=test_user)
    
    data = {
        'old_password': 'WrongPassword123!',
        'new_password': 'NewPassword123!',
        'new_password_confirm': 'NewPassword123!'
    }
    
    response = api_client.post('/api/auth/password-change/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.data['detail'] == 'La contraseña actual es incorrecta.'

@pytest.mark.django_db
def test_password_change_weak_new_password(api_client, test_user):
    """Test de cambio de contraseña con contraseña nueva débil"""
    api_client.force_authenticate(user=test_user)
    
    data = {
        'old_password': 'Testpass123!',
        'new_password': 'weak',
        'new_password_confirm': 'weak'
    }
    
    response = api_client.post('/api/auth/password-change/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'new_password' in response.data

@pytest.mark.django_db
def test_password_change_password_mismatch(api_client, test_user):
    """Test de cambio de contraseña con contraseñas que no coinciden"""
    api_client.force_authenticate(user=test_user)
    
    data = {
        'old_password': 'Testpass123!',
        'new_password': 'NewPassword123!',
        'new_password_confirm': 'DifferentPassword123!'
    }
    
    response = api_client.post('/api/auth/password-change/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'new_password' in response.data

@pytest.mark.django_db
def test_password_change_missing_fields(api_client, test_user):
    """Test de cambio de contraseña con campos faltantes"""
    api_client.force_authenticate(user=test_user)
    
    data = {
        'old_password': 'Testpass123!',
        # Falta new_password
    }
    
    response = api_client.post('/api/auth/password-change/', data)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== CSRF VIEW TESTS ====================

def test_csrf_view_success(api_client):
    """Test de obtención de token CSRF exitoso"""
    response = api_client.get('/api/auth/csrf/')

    assert response.status_code == status.HTTP_200_OK
    assert 'csrfToken' in response.data
    assert response.data['csrfToken'] is not None


# ==================== USER LIST VIEW TESTS ====================

@pytest.mark.django_db
def test_user_list_view_allows_superuser(api_client, superuser, administrator):
    api_client.force_authenticate(user=superuser)

    response = api_client.get('/api/auth/users/')

    assert response.status_code == status.HTTP_200_OK
    emails = [user['email'] for user in response.data]
    assert superuser.email in emails
    assert administrator.email in emails

@pytest.mark.django_db
def test_user_list_view_returns_last_login(api_client, superuser, administrator):
    last_login = timezone.make_aware(datetime(2026, 12, 30, 14, 30))
    Usuario.objects.filter(pk=administrator.pk).update(last_login=last_login)
    api_client.force_authenticate(user=superuser)

    response = api_client.get('/api/auth/users/')

    users = {user['email']: user for user in response.data}
    assert users[administrator.email]['last_login'] == '2026-12-30T14:30:00-03:00'

@pytest.mark.django_db
def test_user_list_view_returns_null_last_login_for_user_who_never_logged_in(api_client, superuser, administrator):
    Usuario.objects.filter(pk=administrator.pk).update(last_login=None)
    api_client.force_authenticate(user=superuser)

    response = api_client.get('/api/auth/users/')

    users = {user['email']: user for user in response.data}
    assert users[administrator.email]['last_login'] is None

@pytest.mark.django_db
def test_user_list_view_denies_administrator(api_client, administrator):
    api_client.force_authenticate(user=administrator)

    response = api_client.get('/api/auth/users/')

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_user_list_view_denies_unauthenticated(api_client):
    response = api_client.get('/api/auth/users/')

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
@patch('autenticacion.views.UserRepository')
def test_user_list_view_returns_500_on_unexpected_error(mock_repository_class, api_client, superuser):
    """
    GET /auth/users/ devuelve 500 si el repository falla inesperadamente.
    """
    mock_repository_class.return_value.get_all_users.side_effect = Exception('boom')
    api_client.force_authenticate(user=superuser)

    response = api_client.get('/api/auth/users/')

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al listar los usuarios.'


# ==================== USER DETAIL VIEW TESTS ====================

@pytest.mark.django_db
def test_user_detail_view_allows_superuser(api_client, superuser, administrator):
    api_client.force_authenticate(user=superuser)

    response = api_client.get(f'/api/auth/users/{administrator.id}/')

    assert response.status_code == status.HTTP_200_OK
    assert response.data['id'] == administrator.id
    assert response.data['email'] == administrator.email
    assert response.data['role'] == administrator.role

@pytest.mark.django_db
def test_user_detail_view_returns_account_status(api_client, superuser, administrator):
    """
    El detalle trae el estado de la cuenta, para cambiar el rol y el estado desde el detalle en mobile.
    """
    last_login = timezone.make_aware(datetime(2026, 12, 30, 14, 30))
    Usuario.objects.filter(pk=administrator.pk).update(last_login=last_login, approved_at=None, is_active=False)
    api_client.force_authenticate(user=superuser)

    response = api_client.get(f'/api/auth/users/{administrator.id}/')

    assert response.data['is_active'] is False
    assert response.data['approved_at'] is None
    assert response.data['last_login'] == '2026-12-30T14:30:00-03:00'

@pytest.mark.django_db
def test_user_detail_view_denies_administrator(api_client, administrator, superuser):
    api_client.force_authenticate(user=administrator)

    response = api_client.get(f'/api/auth/users/{superuser.id}/')

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_user_detail_view_denies_unauthenticated(api_client, superuser):
    response = api_client.get(f'/api/auth/users/{superuser.id}/')

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_user_detail_view_returns_404_for_nonexistent_user(api_client, superuser):
    api_client.force_authenticate(user=superuser)

    response = api_client.get('/api/auth/users/999999/')

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.data['detail'] == 'Usuario no encontrado.'

@pytest.mark.django_db
@patch('autenticacion.views.UserRepository')
def test_user_detail_view_returns_500_on_unexpected_error(mock_repository_class, api_client, superuser):
    """
    GET /auth/users/<id>/ devuelve 500 si el repository falla inesperadamente.
    """
    mock_repository_class.return_value.get_user_by_id.side_effect = Exception('boom')
    api_client.force_authenticate(user=superuser)

    response = api_client.get(f'/api/auth/users/{superuser.id}/')

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al obtener el usuario.'


# ==================== UPDATE USER STATUS VIEW TESTS ====================

@pytest.mark.django_db
def test_update_user_status_disables_user(api_client, superuser, test_user):
    api_client.force_authenticate(user=superuser)
    assert test_user.is_active is True

    response = api_client.patch(f'/api/auth/users/{test_user.id}/status/', {'is_active': False})

    assert response.status_code == status.HTTP_200_OK
    assert response.data['is_active'] is False
    test_user.refresh_from_db()
    assert test_user.is_active is False

@pytest.mark.django_db
def test_update_user_status_enables_user(api_client, superuser, inactive_user):
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(f'/api/auth/users/{inactive_user.id}/status/', {'is_active': True})

    assert response.status_code == status.HTTP_200_OK
    assert response.data['is_active'] is True
    inactive_user.refresh_from_db()
    assert inactive_user.is_active is True

@pytest.mark.django_db
def test_update_user_status_first_decision_stamps_approved_at(api_client, superuser):
    """
    Un usuario pendiente (approved_at=None) que es rechazado (is_active=False,
    la misma opción en la que ya estaba) queda igual de inactivo pero deja de
    estar "pendiente": approved_at se marca en la primera decisión, sin
    importar si el resultado es activarlo o no.
    """
    pending_user = Usuario.objects.create_user(
        email='pending-status@test.com',
        username='pendingstatus',
        password='Testpass123!',
        role=Usuario.EMPLOYEE,
        is_active=False
    )
    assert pending_user.approved_at is None
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(f'/api/auth/users/{pending_user.id}/status/', {'is_active': False})

    assert response.status_code == status.HTTP_200_OK
    assert response.data['is_active'] is False
    assert response.data['approved_at'] is not None
    pending_user.refresh_from_db()
    assert pending_user.is_active is False
    assert pending_user.approved_at is not None

@pytest.mark.django_db
def test_update_user_status_reapproved_user_does_not_look_pending_again(api_client, superuser):
    """
    Regresión: aprobar a un usuario pendiente y después deshabilitarlo no debe
    volver a dejarlo "pendiente" — approved_at, una vez seteado, no se borra.
    """
    pending_user = Usuario.objects.create_user(
        email='reapproved@test.com',
        username='reapproved',
        password='Testpass123!',
        role=Usuario.EMPLOYEE,
        is_active=False
    )
    api_client.force_authenticate(user=superuser)

    approve_response = api_client.patch(f'/api/auth/users/{pending_user.id}/status/', {'is_active': True})
    assert approve_response.data['approved_at'] is not None
    first_approved_at = approve_response.data['approved_at']

    disable_response = api_client.patch(f'/api/auth/users/{pending_user.id}/status/', {'is_active': False})

    assert disable_response.status_code == status.HTTP_200_OK
    assert disable_response.data['is_active'] is False
    assert disable_response.data['approved_at'] == first_approved_at

@pytest.mark.django_db
def test_update_user_status_self_lockout_blocked(api_client, superuser):
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(f'/api/auth/users/{superuser.id}/status/', {'is_active': False})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    superuser.refresh_from_db()
    assert superuser.is_active is True

@pytest.mark.django_db
def test_update_user_status_cannot_target_superuser(api_client, superuser):
    """
    Un superusuario no puede habilitar/deshabilitar a otro superusuario:
    esa acción se hace fuera de la API.
    """
    other_superuser = Usuario.objects.create_user(
        email='other-superuser@test.com',
        username='othersuperuser',
        password='Testpass123!',
        role=Usuario.SUPERUSER
    )
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(f'/api/auth/users/{other_superuser.id}/status/', {'is_active': False})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    other_superuser.refresh_from_db()
    assert other_superuser.is_active is True

@pytest.mark.django_db
def test_update_user_status_not_found(api_client, superuser):
    api_client.force_authenticate(user=superuser)

    response = api_client.patch('/api/auth/users/999999/status/', {'is_active': False})

    assert response.status_code == status.HTTP_404_NOT_FOUND

@pytest.mark.django_db
def test_update_user_status_missing_is_active(api_client, superuser, test_user):
    """
    Con form-data, un BooleanField ausente se interpreta como checkbox sin
    marcar (False) por diseño de DRF — por eso se manda como JSON acá, que es
    lo que efectivamente envía el frontend (axios con Content-Type json).
    """
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(f'/api/auth/users/{test_user.id}/status/', {}, format='json')

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'is_active' in response.data

@pytest.mark.django_db
def test_update_user_status_denies_administrator(api_client, administrator, test_user):
    api_client.force_authenticate(user=administrator)

    response = api_client.patch(f'/api/auth/users/{test_user.id}/status/', {'is_active': False})

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_update_user_status_denies_unauthenticated(api_client, test_user):
    response = api_client.patch(f'/api/auth/users/{test_user.id}/status/', {'is_active': False})

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
@patch('autenticacion.views.UserRepository')
def test_update_user_status_returns_500_on_unexpected_error(mock_repository_class, api_client, superuser, test_user):
    """
    PATCH /auth/users/<id>/status/ devuelve 500 si el repository falla inesperadamente.
    """
    mock_repository_class.return_value.get_user_by_id.side_effect = Exception('boom')
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(f'/api/auth/users/{test_user.id}/status/', {'is_active': False})

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al actualizar el estado del usuario.'


# ==================== UPDATE USER ROLE VIEW TESTS ====================

@pytest.mark.django_db
def test_update_user_role_promotes_to_administrator(api_client, superuser, test_user):
    api_client.force_authenticate(user=superuser)
    assert test_user.role == Usuario.EMPLOYEE

    response = api_client.patch(
        f'/api/auth/users/{test_user.id}/role/',
        {'role': Usuario.ADMINISTRATOR}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data['role'] == Usuario.ADMINISTRATOR
    test_user.refresh_from_db()
    assert test_user.role == Usuario.ADMINISTRATOR

@pytest.mark.django_db
def test_update_user_role_demotes_to_employee(api_client, superuser, administrator):
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(
        f'/api/auth/users/{administrator.id}/role/',
        {'role': Usuario.EMPLOYEE}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data['role'] == Usuario.EMPLOYEE
    administrator.refresh_from_db()
    assert administrator.role == Usuario.EMPLOYEE

@pytest.mark.django_db
def test_update_user_role_rejects_superuser_role(api_client, superuser, test_user):
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(
        f'/api/auth/users/{test_user.id}/role/',
        {'role': Usuario.SUPERUSER}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    test_user.refresh_from_db()
    assert test_user.role == Usuario.EMPLOYEE

@pytest.mark.django_db
def test_update_user_role_rejects_invalid_role(api_client, superuser, test_user):
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(
        f'/api/auth/users/{test_user.id}/role/',
        {'role': 'not-a-role'}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST

@pytest.mark.django_db
def test_update_user_role_cannot_target_superuser(api_client, superuser, administrator):
    other_superuser = Usuario.objects.create_user(
        email='other-superuser@test.com',
        username='othersuperuser',
        password='Testpass123!',
        role=Usuario.SUPERUSER
    )
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(
        f'/api/auth/users/{other_superuser.id}/role/',
        {'role': Usuario.ADMINISTRATOR}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    other_superuser.refresh_from_db()
    assert other_superuser.role == Usuario.SUPERUSER

@pytest.mark.django_db
def test_update_user_role_not_found(api_client, superuser):
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(
        '/api/auth/users/999999/role/',
        {'role': Usuario.ADMINISTRATOR}
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND

@pytest.mark.django_db
def test_update_user_role_denies_administrator(api_client, administrator, test_user):
    api_client.force_authenticate(user=administrator)

    response = api_client.patch(
        f'/api/auth/users/{test_user.id}/role/',
        {'role': Usuario.ADMINISTRATOR}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
def test_update_user_role_denies_unauthenticated(api_client, test_user):
    response = api_client.patch(
        f'/api/auth/users/{test_user.id}/role/',
        {'role': Usuario.ADMINISTRATOR}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN

@pytest.mark.django_db
@patch('autenticacion.views.UserRepository')
def test_update_user_role_returns_500_on_unexpected_error(mock_repository_class, api_client, superuser, test_user):
    """
    PATCH /auth/users/<id>/role/ devuelve 500 si el repository falla inesperadamente.
    """
    mock_repository_class.return_value.get_user_by_id.side_effect = Exception('boom')
    api_client.force_authenticate(user=superuser)

    response = api_client.patch(
        f'/api/auth/users/{test_user.id}/role/',
        {'role': Usuario.ADMINISTRATOR}
    )

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.data['detail'] == 'Error al actualizar el rol del usuario.'