from odoo import models, fields, api
from odoo.exceptions import UserError

class Ubicacion(models.Model):
    _name = 'gestion.ubicacion'
    _inherit = ['mail.thread']
    _description = 'Ubicación con Mapa'

    name = fields.Char(string='Nombre', required=True)

    latitude = fields.Float(string='Latitud', required=True)
    longitude = fields.Float(string='Longitud', required=True)
    address = fields.Text(string='Dirección')
    type_location = fields.Selection([
        ('ubicacion_partida', 'ubicación de partida'),
        ('ubicacion_destino', 'ubicación de destino')
    ], string='Tipo de ubicación', required=True, default='ubicacion_partida')
    city = fields.Char(string='Ciudad', required=True)
    state = fields.Char(string='Estado', required=True)
    country = fields.Char(string='País', required=True)
    zip_code = fields.Char(string='Código Postal')
    km_distance = fields.Float(string='Distancia (km)', store=True)
    Km_round_trip = fields.Float(string='Distancia (km) Ida y Vuelta', store=True)

    account_id = fields.Many2one('account.account', string='Cuenta Contable')
    destination_price_cellar = fields.Float(string='Precio de Destino Cava', digits=(16, 4))
    destination_price_tank = fields.Float(string='Precio de Destino Tanque', digits=(16, 4))
    destination_price_vat = fields.Float(string='Precio de Destino Batea', digits=(16, 4))

    company_id = fields.Many2one(
        'res.company', 
        string='Compañía', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )


    #funcion para abrir el mapa de OSM por revisar
    """ my_longitude = fields.Float(string='Longitud', default=9.588146)
    my_latitude = fields.Float(string='Latitud', default=-69.178740) """

    """ def open_osm_map(self):
        self.ensure_one()
        if self.my_latitude and self.my_longitude:
            return {
                'type': 'ir.actions.act_url',
                'url': f"https://www.openstreetmap.org/?mlat={self.my_latitude}&mlon={self.my_longitude}#map=18/{self.my_latitude}/{self.my_longitude}",
                'target': 'new',
            }
        else:
            raise UserError("Debe definir latitud y longitud para mostrar la ubicación.") """

