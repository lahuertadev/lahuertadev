from django.urls import resolve, reverse

from auditoria.views import AuditViewSet


def test_audit_detail_url():
    url = reverse('audit-detail', kwargs={'entity': 'buy', 'pk': 5})

    assert url == '/api/audit/buy/5/'
    match = resolve(url)
    assert match.func.cls is AuditViewSet
    assert match.kwargs == {'entity': 'buy', 'pk': 5}


def test_audit_list_url():
    url = reverse('audit-list')

    assert url == '/api/audit/'
    assert resolve(url).func.cls is AuditViewSet
