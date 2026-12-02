"""Servidor de desenvolvimento:  python run.py   (http://127.0.0.1:8000)

Em desenvolvimento (APP_ENV=development, AUTO_BOOTSTRAP=true) o banco é criado/atualizado antes
de subir a API. As contas de teste só são carregadas com SEED_TEST_USERS=true.
"""
import os

from app import create_app

app = create_app()


def _auto_bootstrap() -> None:
    from app.bootstrap import bootstrap

    try:
        bootstrap(app, test_users=app.config["SEED_TEST_USERS"])
    except Exception as exc:  # noqa: BLE001 - a API sobe mesmo assim; o erro explica o que fazer
        print(f"\n⚠ Não foi possível preparar o banco automaticamente: {exc}")
        print("  Confira MYSQL_USER/MYSQL_PASSWORD (ou DATABASE_URL) no .env e se o MySQL está ligado.\n")


if __name__ == "__main__":
    debug = app.config.get("DEBUG", False)
    # com o reloader do Flask o processo roda duas vezes: prepara o banco só no processo filho
    if (
        app.config["ENV_NAME"] == "development"
        and app.config.get("AUTO_BOOTSTRAP")
        and (not debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true")
    ):
        _auto_bootstrap()
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")), debug=debug)
