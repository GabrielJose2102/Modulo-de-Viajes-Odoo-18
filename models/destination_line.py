from math import radians, sin, cos, sqrt, atan2
from odoo import models, fields, api

class DestinationLine(models.Model):
    _name = 'destination.line'
    _description = 'Línea de Destino'
    _order = 'sequence'

    travel_id = fields.Many2one('gestion.viaje', string='Referencia del Viaje', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Secuencia', default=10)

    location_id = fields.Many2one(
        'gestion.ubicacion', 
        string='Ubicación', 
        required=True
    )

    product_id = fields.Many2one(
        'product.product',
        string='Tipo de Flete',
        domain=[('type', '=', 'service')],
        required=True,
        help='Selecciona el servicio o producto a facturar para este destino.'
    )

    


    name = fields.Char(string='Destino', required=True)
    planned_arrival = fields.Datetime(string='Llegada Planificada')
    planned_departure = fields.Datetime(string='Salida Planificada')
    actual_arrival = fields.Datetime(string='Llegada Real')
    actual_departure = fields.Datetime(string='Salida Real')
    billable = fields.Boolean(string='Facturable', default=False)
    invoiced = fields.Boolean(string='Facturado', default=False)

    #ciudad
    city = fields.Char(string='Ciudad', related='location_id.city', store=True, readonly=True)
    #estado
    state = fields.Char(string='Estado', related='location_id.state', store=True, readonly=True)
    #pais
    country = fields.Char(string='Pais', related='location_id.country', store=True, readonly=True)

    #Campos adicionales
    travel_id = fields.Many2one('gestion.viaje', string='Viaje', invisible=True)
    travel_name = fields.Char(string='Nombre del Viaje', related='travel_id.name', store=True, readonly=True)
    destination_completed = fields.Boolean(string='Destino Completo')
    weight_destination = fields.Float(string='Peso (Kg)')
    #destination_price = fields.Float(string='Precio de Destino')
    #campo relacionado con el precio de destino

    #si en viaje el campo tipo de vehiculo es 'cava' entonces el precio de destino es el de la cava
    #si en viaje el campo tipo de vehiculo es 'tanque' entonces el precio de destino es el de tanque
    #si en viaje el campo tipo de vehiculo es 'batea' entonces el precio de destino es el de batea
    

    destination_price_cellar = fields.Float(string='Precio de Destino Cava', related='location_id.destination_price_cellar', store=True, digits=(16, 4))
    destination_price_tank = fields.Float(string='Precio de Destino Tanque', related='location_id.destination_price_tank', store=True, digits=(16, 4))
    destination_price_vat = fields.Float(string='Precio de Destino Batea', related='location_id.destination_price_vat', store=True, digits=(16, 4))
    destination_price = fields.Float(string='Precio de Destino', compute='_compute_destination_price', store=True, digits=(16, 4))

    @api.depends('travel_id.tipo_vehiculo', 'destination_price_cellar', 'destination_price_tank', 'destination_price_vat')
    def _compute_destination_price(self):
        for record in self:
            if record.travel_id.tipo_vehiculo.name == 'CAVA':
                record.destination_price = record.destination_price_cellar
            elif record.travel_id.tipo_vehiculo.name == 'TANQUES GRANELERO':
                record.destination_price = record.destination_price_tank
            elif record.travel_id.tipo_vehiculo.name == 'BATEA':
                record.destination_price = record.destination_price_vat
            else:
                record.destination_price = 0.0

    destination_amount = fields.Float(string='Cantidad', default=0.0)
    destination_currency = fields.Many2one('res.currency', string='Moneda de Destino')

    total_price = fields.Float(string='Precio Total', compute='_compute_total_price', digits=(16, 4))
    sum_total_price = fields.Float(string='Suma de Precios', compute='_compute_total_price', digits=(16, 4))
    sum_total_amount = fields.Float(string='Cantidad Total', compute='_compute_total_amount')
    sum_total_distance = fields.Float(string='Suma de Distancias', compute='_compute_sum_total_distance')

    #account_id = fields.Many2one('account.account', string='Cuenta Contable')

    """ account_id = fields.Many2one(
        'account.account',
        string='Cuenta Contable',
        related='product_id.property_account_income_id',
        store=True,
        readonly=True
    ) """

    account_id = fields.Many2one(
    'account.account',
    string='Cuenta Contable',
    compute='_compute_account_id',
    store=True,
    readonly=False,
)

    @api.depends('product_id.property_account_income_id', 'product_id.categ_id.property_account_income_categ_id')
    def _compute_account_id(self):
        for record in self:
            if record.product_id and record.product_id.property_account_income_id:
                record.account_id = record.product_id.property_account_income_id.id
            elif record.product_id and record.product_id.categ_id and record.product_id.categ_id.property_account_income_categ_id:
                record.account_id = record.product_id.categ_id.property_account_income_categ_id.id
            else:
                record.account_id = False
    #account_id = fields.Many2one(string='Cuentas Contables', related='travel_id.cliente_id.property_account_receivable_id', store=True, readonly=True)
    
    # Cuenta contable para la facturación
    #account_id = fields.Many2one(string='Cuentas Contables', related='incentive_id.account_id', store=True, readonly=True)

    #sumatoria de distancia
    @api.depends('distance_from_start')
    def _compute_sum_total_distance(self):
        for record in self:
            record.sum_total_distance = sum(line.distance_from_start for line in self if line.distance_from_start)


    # Campos calculados total precio y cantidad
    @api.depends('destination_price', 'destination_amount')
    def _compute_total_price(self):
        for record in self:
            record.total_price = record.destination_price * record.destination_amount

    #sumatoria de cantidad total
    @api.depends('destination_amount')
    def _compute_total_amount(self):
        for record in self:
            record.total_amount = sum(line.destination_amount for line in self if line.destination_amount)

    #sumatoria de precio total
    @api.depends('total_price')
    def _compute_sum_total_price(self):
        for record in self:
            record.sum_total_price = sum(line.total_price for line in self if line.total_price)
    


    # Campos relacionados con longitud y latitud
    latitude = fields.Float(
        string='Latitud', 
        related='location_id.latitude', 
        readonly=True, 
        store=True,
        digits='Coordenadas GPS'
    )
    longitude = fields.Float(
        string='Longitud', 
        related='location_id.longitude', 
        readonly=True, 
        store=True,
        digits='Coordenadas GPS'
    )

    # campo km_distance 
    km_distance = fields.Float(
        string='Distancia (km)',
        related='location_id.km_distance',
        readonly=True,
        store=True,
    )

    # campo Km_round_trip
    Km_round_trip = fields.Float(
        string='Distancia (km) Ida y Vuelta',
        related='location_id.Km_round_trip',
        readonly=True,
        store=True,
    )

    # Campo calculado para la distancia
    distance_from_start = fields.Float(
        string='Distancia desde el Punto de Partida (km)', 
        compute='_compute_distance_from_start', 
        store=True
    )

    status = fields.Selection([
        ('pending', 'Pendiente'),
        ('in_progress', 'En Progreso'),
        ('completed', 'Completado'),
        ('canceled', 'Cancelado')
    ], string='Estado', default='pending', required=True)
    notes = fields.Text(string='Notas')


    @api.depends('latitude', 'longitude', 'travel_id.partida_latitud', 'travel_id.partida_longitud')
    def _compute_distance_from_start(self):
        """Calcula la distancia en kilómetros desde el punto de partida."""

        #antes de calcular la distancia necesito que la latitud y longitud se dividan entre 1000000
        """ self.latitude = self.latitude
        self.longitude = self.longitude
        self.travel_id.partida_latitud = self.travel_id.partida_latitud
        self.travel_id.partida_longitud = self.travel_id.partida_longitud """

        

        for record in self:
            if record.latitude and record.longitude and record.travel_id.partida_latitud and record.travel_id.partida_longitud:
                # Coordenadas del punto de partida
                lat1 = radians(record.travel_id.partida_latitud / 1000000)
                lon1 = radians(record.travel_id.partida_longitud / 1000000)

                # Coordenadas del destino
                lat2 = radians(record.latitude / 1000000)
                lon2 = radians(record.longitude / 1000000)

                # Fórmula de Haversine
                dlat = lat2 - lat1
                dlon = lon2 - lon1
                a = sin(dlat / 2)**2 + cos(lat1) * cos(lat2) * sin(dlon / 2)**2
                c = 2 * atan2(sqrt(a), sqrt(1 - a))
                radius = 6371  # Radio de la Tierra en kilómetros
                record.distance_from_start = radius * c
            else:
                record.distance_from_start = 0.0

    # Campo para actualizar el nombre de la ubicación
    @api.onchange('location_id')
    def _onchange_location_id(self):
        if self.location_id:
            self.name = self.location_id.name


    # metodo para eliminar la línea de destino al precionar el boton de eliminar
    """ @api.model
    def unlink(self):
        for record in self:
            if record.travel_id.state == 'done':
                raise UserError('No se puede eliminar una línea de destino de un viaje ya completado.')
        return super(DestinationLine, self).unlink() """