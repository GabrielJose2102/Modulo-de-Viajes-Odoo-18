from odoo import models, fields

class FleetArrivalLog(models.Model):
    _name = 'fleet.arrival.log'
    _description = 'Registro de llegada de vehículos'
    _order = 'fecha_registro desc'

    fecha_registro = fields.Datetime(string='Fecha de registro', required=True, default=fields.Datetime.now)
    vehiculo_id = fields.Many2one('fleet.vehicle', string='Vehículo', required=True, store=True)
    viaje_id = fields.Many2one('gestion.viaje', string='Viaje vinculado', required=False, store=True)

    # Datos de llegada
    kilometraje_llegada = fields.Float(string='Kilometraje de llegada', required=False, store=True)
    combustible_llegada = fields.Float(string='Combustible de llegada (litros)', required=False, store=True)
    combustible_llegada2do = fields.Float(string='Combustible de llegada 2do Tanque (litros)', required=False, store=True)
    horas_vehiculo = fields.Float(string='Horas de vehículo a la llegada', required=False, store=True)

    # Datos de salida
    kilometraje_salida = fields.Float(string='Kilometraje de salida', required=False, store=True)
    combustible_salida = fields.Float(string='Combustible de salida (litros)', required=False, store=True)
    combustible_salida2do = fields.Float(string='Combustible de salida 2do Tanque (litros)', required=False, store=True)
    horas_salida = fields.Float(string='Horas de vehículo a la salida', required=False, store=True)