"""Testes de integração: precisam de um PostgreSQL em TEST_DATABASE_URL.

Os testes APAGAM a tabela `assinaturas`, por isso usam uma variável própria e
nunca a AIVEN_DB_URL (que pode apontar para o banco de verdade). Local:

    TEST_DATABASE_URL=postgres://usuario:senha@localhost:5432/teste pytest

No GitHub Actions, o workflow sobe um PostgreSQL de teste sozinho.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

TEST_URL = os.environ.get("TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(not TEST_URL, reason="TEST_DATABASE_URL não definida")

# uma assinatura válida para reaproveitar nos testes
ASSINATURA = {
    "servico": "Spotify",
    "categoria": "música",
    "valor_mensal": "21,90",
    "dia_cobranca": "10",
    "status": "ativa",
}


@pytest.fixture()
def client(monkeypatch):
    # o app lê AIVEN_DB_URL; nos testes ela aponta para o banco de teste
    monkeypatch.setenv("AIVEN_DB_URL", TEST_URL)
    import app as app_module
    import db

    db._schema_ready = False
    db.ensure_schema()
    with db.cursor() as cur:
        cur.execute("TRUNCATE assinaturas RESTART IDENTITY;")
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


CONTA_CONEXOES = "SELECT count(*) AS n FROM pg_stat_activity WHERE datname = current_database();"


def api(client):
    return client.get("/api/assinaturas").get_json()


def test_healthz_ok(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_healthz_mostra_versao(client, monkeypatch):
    monkeypatch.setenv("RENDER_GIT_COMMIT", "abc123")
    assert client.get("/healthz").get_json()["version"] == "abc123"


def test_crud_completo(client):
    # criar (o valor com vírgula também vale)
    resp = client.post("/assinaturas", data=ASSINATURA)
    assert resp.status_code == 302

    # listar: confere todos os campos
    dados = api(client)
    assert len(dados["assinaturas"]) == 1
    a = dados["assinaturas"][0]
    assert a["servico"] == "Spotify"
    assert a["categoria"] == "música"
    assert a["valor_mensal"] == "21.90"
    assert a["dia_cobranca"] == 10
    assert a["status"] == "ativa"
    assert dados["total_mensal"] == "21.90"
    assinatura_id = a["id"]
    assert client.get("/").status_code == 200
    assert client.get(f"/assinaturas/{assinatura_id}/editar").status_code == 200

    # editar
    novos = dict(ASSINATURA, servico="Spotify Duo", valor_mensal="27.90", dia_cobranca="15")
    resp = client.post(f"/assinaturas/{assinatura_id}", data=novos)
    assert resp.status_code == 302
    editada = api(client)["assinaturas"][0]
    assert editada["servico"] == "Spotify Duo"
    assert editada["valor_mensal"] == "27.90"
    assert editada["dia_cobranca"] == 15

    # excluir
    resp = client.post(f"/assinaturas/{assinatura_id}/excluir")
    assert resp.status_code == 302
    assert api(client)["assinaturas"] == []


def test_api_vazia(client):
    assert api(client) == {"total_mensal": "0", "assinaturas": []}
    pagina = client.get("/").get_data(as_text=True)
    assert "Nenhuma assinatura ainda" in pagina
    assert "R$ 0,00" in pagina


def test_total_ignora_canceladas(client):
    client.post("/assinaturas", data=ASSINATURA)
    client.post("/assinaturas", data=dict(ASSINATURA, servico="Netflix", valor_mensal="39.90"))
    client.post(
        "/assinaturas",
        data=dict(ASSINATURA, servico="Antiga", valor_mensal="100", status="cancelada"),
    )
    dados = api(client)
    assert len(dados["assinaturas"]) == 3
    assert dados["total_mensal"] == "61.80"


def test_cancelar_pela_edicao_tira_do_total(client):
    client.post("/assinaturas", data=ASSINATURA)
    assert api(client)["total_mensal"] == "21.90"
    assinatura_id = api(client)["assinaturas"][0]["id"]
    client.post(f"/assinaturas/{assinatura_id}", data=dict(ASSINATURA, status="cancelada"))
    assert api(client)["total_mensal"] == "0"


def test_categoria_vazia(client):
    resp = client.post("/assinaturas", data=dict(ASSINATURA, categoria=""))
    assert resp.status_code == 302
    assert "Sem categoria" in client.get("/").get_data(as_text=True)


def test_ordem_ativas_primeiro(client):
    velha = dict(ASSINATURA, servico="Velha", status="cancelada", dia_cobranca="1")
    client.post("/assinaturas", data=velha)
    client.post("/assinaturas", data=dict(ASSINATURA, servico="Nova", dia_cobranca="20"))
    nomes = [a["servico"] for a in api(client)["assinaturas"]]
    assert nomes == ["Nova", "Velha"]


def test_formato_brl_na_tela(client):
    client.post("/assinaturas", data=dict(ASSINATURA, valor_mensal="1234.5"))
    assert "R$ 1.234,50" in client.get("/").get_data(as_text=True)


def test_nome_com_html_e_escapado(client):
    client.post("/assinaturas", data=dict(ASSINATURA, servico="<script>alert(1)</script>"))
    pagina = client.get("/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in pagina
    assert "&lt;script&gt;" in pagina


def test_servico_obrigatorio(client):
    resp = client.post("/assinaturas", data=dict(ASSINATURA, servico="   "))
    assert resp.status_code == 400
    # a mensagem aparece numa página do app
    assert "O nome do serviço é obrigatório." in resp.get_data(as_text=True)


def test_texto_longo_demais(client):
    assert client.post("/assinaturas", data=dict(ASSINATURA, servico="x" * 81)).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, categoria="x" * 81)).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, servico="x" * 80)).status_code == 302


def test_valor_invalido(client):
    assert client.post("/assinaturas", data=dict(ASSINATURA, valor_mensal="abc")).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, valor_mensal="-5")).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, valor_mensal="")).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, valor_mensal="NaN")).status_code == 400


@pytest.mark.parametrize(
    "valor", ["1e30", "99999999999", "100000000", "123456789012345678901234567890"]
)
def test_valor_grande_demais_da_400_e_nao_500(client, valor):
    assert client.post("/assinaturas", data=dict(ASSINATURA, valor_mensal=valor)).status_code == 400
    assert api(client)["assinaturas"] == []


def test_valor_maximo_aceito(client):
    resp = client.post("/assinaturas", data=dict(ASSINATURA, valor_mensal="99999999.99"))
    assert resp.status_code == 302
    assert api(client)["assinaturas"][0]["valor_mensal"] == "99999999.99"


def test_valor_zero_e_arredondamento(client):
    client.post("/assinaturas", data=dict(ASSINATURA, valor_mensal="0"))
    client.post("/assinaturas", data=dict(ASSINATURA, servico="B", valor_mensal="10.005"))
    valores = sorted(a["valor_mensal"] for a in api(client)["assinaturas"])
    assert valores == ["0.00", "10.00"]  # arredonda metade para o par (10.005 vira 10.00)


def test_dia_e_status_invalidos(client):
    assert client.post("/assinaturas", data=dict(ASSINATURA, dia_cobranca="32")).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, dia_cobranca="0")).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, dia_cobranca="x")).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, status="pausada")).status_code == 400
    assert client.post("/assinaturas", data=dict(ASSINATURA, dia_cobranca="31")).status_code == 302


def test_assinatura_inexistente(client):
    assert client.get("/assinaturas/9999/editar").status_code == 404
    assert client.post("/assinaturas/9999/excluir").status_code == 404
    assert client.post("/assinaturas/9999", data=ASSINATURA).status_code == 404


def test_rota_inexistente(client):
    assert client.get("/nao-existe").status_code == 404


def test_nao_vaza_conexoes(client):
    import db

    with db.cursor() as cur:
        cur.execute(CONTA_CONEXOES)
        antes = cur.fetchone()["n"]
    for _ in range(30):
        client.get("/")
    with db.cursor() as cur:
        cur.execute(CONTA_CONEXOES)
        depois = cur.fetchone()["n"]
    assert depois <= antes + 1


def test_healthz_sem_banco(client, monkeypatch):
    monkeypatch.setenv("AIVEN_DB_URL", "postgres://x:y@127.0.0.1:1/nada")
    resp = client.get("/healthz")
    assert resp.status_code == 503


def test_pagina_com_banco_fora_da_503_amigavel(client, monkeypatch):
    import db

    monkeypatch.setenv("AIVEN_DB_URL", "postgres://x:y@127.0.0.1:1/nada")
    db._schema_ready = False
    resp = client.get("/")
    assert resp.status_code == 503
    assert "Banco indisponível" in resp.get_data(as_text=True)


def test_url_do_banco_ausente_da_503(client, monkeypatch):
    import db

    monkeypatch.delenv("AIVEN_DB_URL")
    db._schema_ready = False
    assert client.get("/").status_code == 503
