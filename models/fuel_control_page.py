from odoo import models, fields, api

class FuelControlPage(models.Model):
    _name = 'fuel.control.page'
    _description = 'Página de Control de Combustible'

    
    name = fields.Char(string='Nombre', related='fuel_id.name', store=True, readonly=True)
    fuel_control_id = fields.Many2one('fuel.control', string='Control de Combustible', required=True)
    description = fields.Text(string='Descripción')
    date = fields.Date(string='Fecha')

    vehicle_plate = fields.Char(string='Placa del Vehículo')
    vehicle_number = fields.Char(string='Número del Vehículo')
    start_km = fields.Float(string='Kilómetros Iniciales')
    end_km = fields.Float(string='Kilómetros Finales')
    fuel_start_liters = fields.Float(string='Litros Iniciales')
    fuel_end_liters = fields.Float(string='Litros Finales')
    fuel_load = fields.Float(string='Carga de Combustible')
    description_fuel_load = fields.Text(string='Descripción de la Carga de Combustible')
    price_per_liter = fields.Float(string='Precio por Litro')

    company_id = fields.Many2one(
        'res.company', 
        string='Compañía', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )
    

    fuel_id = fields.Many2one('gestion.viaje', string='Referencia del Viaje', required=True, ondelete='cascade')

    @api.onchange('fuel_id')
    def _onchange_fuel_id(self):
        if self.fuel_id:
            self.name = self.fuel_id.name