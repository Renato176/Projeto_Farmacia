import reflex as rx

config = rx.Config(
    app_name="farmacia",
    backend_port=8001,
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
        rx.plugins.RadixThemesPlugin(
            theme=rx.theme(appearance="light", accent_color="green", panel_background="solid"),
        ),
    ]
)
