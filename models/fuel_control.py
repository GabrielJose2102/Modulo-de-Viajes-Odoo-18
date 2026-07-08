from odoo import models, fields, api

class FuelControl(models.Model):
    _name = 'fuel.control'
    _description = 'Control de Combustible'

    travel_name_id = fields.Many2one(
        'gestion.viaje', 
        string='Referencia del Viaje', 
        ondelete='cascade'
    )

    #campos relevantes
    name = fields.Char(string='Identificador', required=True, readonly=True, default=lambda self: self.env['ir.sequence'].next_by_code('fuel.control'))
    vehicle_plate = fields.Char(string='Placa del Vehículo')
    vehicle_number = fields.Char(string='Número del Vehículo')
    travel_name = fields.Char(string='Código del Viaje')
    travel_status = fields.Selection([
        ('verificar_combustible', 'Verificar Combustible'),
        ('verificar_combustible_llegada', 'Verificar Combustible Llegada'),
    ], string='Estado del Viaje', default=lambda self: self.env.context.get('default_travel_status'))

    # Otros campos existentes
    nro_vehiculo = fields.Char(string='Número del Vehículo')
    chofer = fields.Char(string='Chofer')
    fecha_salida = fields.Datetime(string='Fecha de Salida')
    fecha_llegada = fields.Datetime(string='Fecha de Llegada')
    destino_viaje = fields.Char(string='Destino del Viaje')
    start_km = fields.Float(string='Kilómetros Iniciales')
    end_km = fields.Float(string='Kilómetros Finales')
    fuel_start_liters = fields.Float(string='Litros Iniciales')
    fuel_end_liters = fields.Float(string='Litros Finales')

    litros_estimados = fields.Float(
        string='Litros Estimados',
        compute='_compute_litros_estimados',
        store=True
    )

    fuel_load = fields.Float(string='Carga de Combustible')
    price_per_liter = fields.Float(string='Precio por Litro')
    description_fuel_load = fields.Text(string='Descripción de Carga de Combustible')

    rendimiento_km_litro = fields.Float(string='Rendimiento (km/litro)')

    fuel_consumption = fields.Float(string='Consumo de Combustible', compute='_compute_fuel_consumption', store=True)
    distance_traveled = fields.Float(string='Kilómetros Recorridos', compute='_compute_distance_traveled', store=True)
    total_fuel_cost = fields.Float(string='Costo Total del Combustible', digits=(16, 4), compute='calculate_total_fuel_cost', store=True)

    diferencia_consumo = fields.Float(
        string='Diferencia de Consumo',
        compute='_compute_diferencia_consumo',
        store=True
    )

    company_id = fields.Many2one(
        'res.company', 
        string='Compañía', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )

    @api.depends('fuel_consumption', 'litros_estimados')
    def _compute_diferencia_consumo(self):
        for record in self:
            record.diferencia_consumo = record.fuel_consumption - record.litros_estimados

    @api.depends('fuel_start_liters', 'fuel_load', 'fuel_end_liters')
    def _compute_fuel_consumption(self):
        for record in self:
            record.fuel_consumption = (record.fuel_start_liters + record.fuel_load) - record.fuel_end_liters

    @api.depends('start_km', 'end_km')
    def _compute_distance_traveled(self):
        for record in self:
            if record.start_km and record.end_km:
                record.distance_traveled = record.end_km - record.start_km
            else:
                record.distance_traveled = 0.0

    _sql_constraints = [
        ('unique_travel_name', 'unique(travel_name)', 'El código del viaje debe ser único.')
    ]

    def action_confirm_fuel_start(self):
        """Confirma el control de combustible inicial y actualiza el estado del viaje."""
        self.ensure_one()
        # Actualiza el estado del viaje a "En Curso"
        travel = self.env['gestion.viaje'].search([('name', '=', self.travel_name)])
        if travel:
            travel.write({'estado_viaje': 'en_curso'})
        else:
            raise ValueError("El viaje no existe.")

    def action_update_fuel_end(self):
        """Actualiza el control de combustible final."""
        self.ensure_one()
        # Actualiza el estado del viaje a "Finalizado"
        travel = self.env['gestion.viaje'].search([('name', '=', self.travel_name)])
        if travel:
            travel.write({'estado_viaje': 'finalizado'})
        else:
            raise ValueError("El viaje no existe.")
        # Actualiza los kilómetros finales y el combustible final
        travel.write({
            'end_km': self.end_km,
            'fuel_end_liters': self.fuel_end_liters,
        })

    @api.onchange('travel_name')
    def _onchange_travel_name(self):
        if self.travel_name:
            viaje = self.env['gestion.viaje'].search([('name', '=', self.travel_name)], limit=1)
            self.travel_name_id = viaje.id if viaje else False

    @api.model
    def create(self, vals):
        # Verifica si 'travel_name' está en vals y no está vacío
        if 'travel_name' in vals and vals['travel_name']:
            vals['name'] = vals['travel_name']
        return super(FuelControl, self).create(vals)


    # Metodo para calcular el precio total del combustible
    @api.depends('fuel_consumption', 'price_per_liter', 'fuel_start_liters', 'fuel_end_liters', 'fuel_load')
    def _compute_total_fuel_cost(self):
        for record in self:
            if record.fuel_consumption and record.price_per_liter:
                record.total_fuel_cost = record.fuel_consumption * record.price_per_liter
            else:
                record.total_fuel_cost = 0.0


    # Metodo para calcular los litros estimados
    @api.depends('distance_traveled', 'rendimiento_km_litro')
    def _compute_litros_estimados(self):
        for record in self:
            if record.rendimiento_km_litro and record.distance_traveled:
                record.litros_estimados = record.distance_traveled / record.rendimiento_km_litro
            else:
                record.litros_estimados = 0.0

