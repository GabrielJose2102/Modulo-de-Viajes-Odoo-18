from odoo import models, fields, api

class TicketRecarga(models.Model):  # Cambia TransientModel por Model
    _name = 'ticket.recarga'  # Cambia el nombre técnico si lo deseas
    _description = 'Ticket para recarga de combustible'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _check_company_auto = True
    _check_company_domain = models.check_companies_domain_parent_of


    viaje_id = fields.Many2one('gestion.viaje', string="Viaje", tracking=True)
    vehiculo_id = fields.Many2one(related="viaje_id.vehiculo_id", string="Vehículo", readonly=True, tracking=True)
    license_plate = fields.Char(related="viaje_id.vehiculo_id.license_plate", string="Placa", readonly=True, tracking=True)
    destino = fields.Char(related="viaje_id.farthest_destination.name", string="Destino", readonly=True, tracking=True)

    remanente = fields.Float(string="Remanente", tracking=True)
    kilometros = fields.Float(string="Kilómetros", tracking=True)

    tipo_recarga = fields.Selection([
        ('VEHICULO', 'VEHICULO'),
        ('BIDON', 'BIDON'),
        ('CALDERA/PLANTA ELECTRICA', 'CALDERA/PLANTA ELECTRICA')
    ], string="Tipo de Recarga", tracking=True)

    tipo_combustible = fields.Selection([
        ('gasolina', 'GASOLINA'),
        ('gasoil', 'GASOIL'),
    ], string="Tipo de Combustible", tracking=True)

    litros = fields.Float(string="LitrosLitros a Recargar", tracking=True)
    litros_recargados = fields.Float(string="LitrosLitros a Recargados", tracking=True)

    autorizado_por = fields.Char(string="Autorizado por", tracking=True)
    despachado_por = fields.Char(string="Despachado por", tracking=True)
    cerrado = fields.Boolean(string="Cerrado", default=False, tracking=True)
    creado_por = fields.Many2one('res.users', string="Creado por", default=lambda self: self.env.user, readonly=True, tracking=True)
    fecha_despacho = fields.Datetime(string="Fecha de Despacho", default=fields.Datetime.now, tracking=True)

    # Suma de remanente + litros_recargados
    total_litros = fields.Float(
        string='Total de Litros',
        compute='_compute_total_litros',
        store=True
    )

    @api.depends('remanente', 'litros_recargados')
    def _compute_total_litros(self):
        for record in self:
            record.total_litros = record.remanente + record.litros_recargados

    company_id = fields.Many2one(
        'res.company', 
        string='Compañía', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )

    # fecha de creacion

    def action_generar_ticket(self):
        """ Acción para abrir el reporte del ticket """
        return self.env.ref('tu_modulo.report_ticket_recarga').report_action(self)
    

    def action_cerrar_ticket(self):
        """ Acción para cerrar el ticket """
        self.cerrado = True

    #cuando se llene el campo de litros_recargados, llenar el despachado_por con el usuario actual
    @api.onchange('litros_recargados')
    def _onchange_litros_recargados(self):
        for record in self:
            if record.litros_recargados > 0:
                record.despachado_por = self.env.user.name
            else:
                record.despachado_por = False

    #cuando se llene el campo de litros_recargados, llenar el campo de fecha_despacho con la fecha actual
    @api.onchange('litros_recargados')
    def _onchange_fecha_despacho(self):
        for record in self:
            if record.litros_recargados > 0:
                record.fecha_despacho = fields.Datetime.now()
            else:
                record.fecha_despacho = False
