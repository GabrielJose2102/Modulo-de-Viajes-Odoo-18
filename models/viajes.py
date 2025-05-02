from odoo import models, fields, api

class Viaje(models.Model):
    _name = 'gestion.viaje'
    _description = 'Gestión de Viajes'

    name = fields.Char(string='Nombre del Viaje', required=True, default=lambda self: self.env['ir.sequence'].next_by_code('gestion.viaje'))
    cliente_id = fields.Many2one('res.partner', string='Cliente')
    fecha_creacion = fields.Datetime(string='Fecha de Creación', default=fields.Datetime.now)
    fecha_salida = fields.Datetime(string='Fecha de Salida')
    fecha_llegada = fields.Datetime(string='Fecha de Llegada')
    estado_viaje = fields.Selection([
        ('borrador', 'Borrador'),
        ('asignado', 'Asignado'),
        ('en_curso', 'En Curso'),
        ('finalizado', 'Finalizado')
    ], string='Estado del Viaje', default='borrador', tracking=True)
    vehiculo_id = fields.Many2one('fleet.vehicle', string='Vehículo Asignado')
    placa_vehiculo = fields.Char(string='Placa del Vehículo', related='vehiculo_id.license_plate', readonly=True)
    tipo_vehiculo = fields.Many2one(string='Tipo de Vehículo', related='vehiculo_id.category_id', readonly=True)
    nro_Vehiculo = fields.Char(string='Nro de Vehiculo', related='vehiculo_id.x_studio_nro_vehculo', readonly=True)
    chofer_id = fields.Many2one('hr.employee', string='Chofer Asignado')
    """ zona_region_ids = fields.Many2many('gestion.zona', string='Zona o Región', relation='viaje_zona_rel')
    punto_partida_id = fields.Many2one('gestion.ubicacion', string='Punto de Partida') """
    comentarios = fields.Text(string='Comentarios Generales')

    descripcion = fields.Text(string='Descripción del Viaje')
    costo = fields.Float(string='Costo del Viaje')
    cupos_disponibles = fields.Integer(string='Cupos Disponibles')

    @api.depends('costo', 'cupos_disponibles')
    def _compute_total(self):
        for record in self:
            record.total = record.costo * record.cupos_disponibles

    total = fields.Float(string='Costo Total', compute='_compute_total')