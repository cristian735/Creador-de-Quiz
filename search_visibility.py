from flask import Response, request

SITE = "https://creador-de-quiz.onrender.com"


def configure_search(app):
    @app.get("/googlef02e25303d80f50d.html")
    def google_verification():
        return app.send_static_file("googlef02e25303d80f50d.html")

    @app.get("/robots.txt")
    def robots():
        return Response(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n",
                        mimetype="text/plain")

    @app.get("/sitemap.xml")
    def sitemap():
        return Response(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f'<url><loc>{SITE}/</loc></url></urlset>', mimetype="application/xml")

    @app.after_request
    def search_headers(response):
        if request.path.startswith(("/api/", "/videos/", "/static/videos/", "/studio", "/lab")):
            response.headers["X-Robots-Tag"] = "noindex, nofollow"
        return response
