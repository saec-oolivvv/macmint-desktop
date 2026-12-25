"""The "About SAEC" window: who makes MacMint, and what else they make."""
from i18n import _

SITE = "https://saec.me"
MAIL = "contact@saec.me"


def products():
    return [
        ("Coprio", "https://coprio.cloud", _("Co-ownership management for Belgian property managers: buildings, finance, meetings.")),
        ("KitLegal", "https://kitlegal.eu", _("Legal notices, privacy policy, cookies and terms, made to measure for your site.")),
        ("SignTap", "https://signtap.eu", _("Electronic signature for your PDFs, with an audit certificate.")),
        ("FlexQR", "https://flexqr.eu", _("Dynamic QR codes with your logo: the link can be changed after printing.")),
        ("PureStats", "https://purestats.eu", _("Web statistics without cookies, designed for the GDPR.")),
        ("BatiTrack", "https://batitrack.be", _("Site attendance and mobility allowances for Belgian construction companies.")),
        ("Moto-Concess", "https://moto-concess.be", _("Workshop, stock, quotes and invoices for motorcycle dealers.")),
        ("MintMail", "https://github.com/saec-oolivvv/mintmail", _("Free mail client for Linux.")),
    ]


def window(Gtk, app=None, parent=None):
    win = Gtk.Window(title=_("About SAEC"), icon_name="macmint-logo", resizable=False)
    if app:
        win.set_application(app)
    if parent:
        win.set_transient_for(parent)
    win.set_position(Gtk.WindowPosition.CENTER)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin=28)
    win.add(box)
    title = Gtk.Label()
    title.set_markup("<span size='xx-large' weight='bold'>SAEC</span>")
    box.add(title)
    box.add(Gtk.Label(label=_("Independent software studio in London and Walloon Brabant, Belgium.\n"
                              "Custom CRM, ERP and web platforms, performance, automation and security. The source code is yours."),
                      wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=62))
    links = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
    site = Gtk.LinkButton(uri=SITE, label="saec.me")
    links.add(site)
    links.add(Gtk.LinkButton(uri="mailto:" + MAIL, label=MAIL))
    box.add(links)
    heading = Gtk.Label(xalign=0, margin_top=4)
    heading.set_markup("<b>%s</b>" % _("Our online services and apps"))
    box.add(heading)
    grid = Gtk.Grid(column_spacing=28, row_spacing=14, column_homogeneous=True)
    for index, (name, url, text) in enumerate(products()):
        cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        link = Gtk.Label(xalign=0)
        link.set_markup("<a href='%s'><b>%s</b></a>" % (url, name))
        link.set_tooltip_text(url)
        cell.add(link)
        cell.add(Gtk.Label(label=text, xalign=0, wrap=True, max_width_chars=36, width_chars=36))
        grid.attach(cell, index % 2, index // 2, 1, 1)
    box.add(grid)
    win.show_all()
    site.grab_focus()
    return win
