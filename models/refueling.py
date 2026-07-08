from odoo import models, fields

class RecargaCombustible(models.Model):
    _name = 'recarga.combustible'
    _description = 'Generar tickets para recarga de combustible'

    
    recharge_type = fields.Selection([
        ('vehiculo','vehiculo'),
        ('bidon','bidon')], 
        string='Tipo de Recarga', required= True)
    vehicle_tank = fields.Many2one('fleet.vehicle', string='Vehículo Asignado', tracking=True)
    mileage = fields.Float(string = 'Kilometraje', required = True)
    mileage_refueling = fields.Float(string = 'Kilometraje(al surtir)', required = True)
    remainder = fields.Float(string = 'Remanente de Combustible', required = True)
    fuel_type = fields.Selection([
        ('gasoil','gasoil'),
        ('gasolina','gasolina')], 
        string = 'Tipo de Combustible', required = True)
    liters_recharge = fields.Float(string = 'Litros a Recargar', required = True)
    refilled_liters = fields.Float(string = 'Litros Recargados', required = True)
    close_ticket = fields.Boolean (string = 'Cerrar Ticket', default = False)
    change = fields.Boolean(string = 'Cambio', default = False)
    observations = fields.Text(string = 'Observaciones')
    delivery_date = fields.Datetime(string = 'Fecha de Surtido / Medicion de tanque')    
    journey = fields.Many2one('gestion.viaje', string = 'Viaje', required = True)
    annular = fields.Boolean(string = 'Anular', default = False)
    company_id = fields.Many2one(
        'res.company', 
        string='Compañía', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )










