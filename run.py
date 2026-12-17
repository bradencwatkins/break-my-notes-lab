from app import create_app
from app.csrf_shop import create_shop_app
from threading import Thread
from werkzeug.serving import make_server

app = create_app()

if __name__ == "__main__":
    shop = create_shop_app(app.config["SECRET_KEY"])
    server = make_server("127.0.0.1", 5001, shop, threaded=True)
    Thread(target=server.serve_forever, daemon=True).start()
    print("Chapter 4 demo shop: http://127.0.0.1:5001/shop")
    try:
        app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
    finally:
        server.shutdown()
        server.server_close()
