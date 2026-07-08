from odoo import models, fields, api
from odoo.exceptions import UserError

class TravelIncentiveLine(models.Model):
    """
    Modelo para gestionar las líneas de incentivos asociadas a un viaje.
    
    Este modelo maneja la relación entre los incentivos configurados y su aplicación
    a viajes específicos, calculando automáticamente los montos ganados basados en
    los kilómetros recorridos y los criterios establecidos.
    """
    _name = 'travel.incentive.line'
    _description = 'Líneas de Incentivos de Viaje'
    _order = 'sequence, id'

    # ==================== CAMPOS BÁSICOS ====================
    # Campo para ordenar las líneas de incentivo
    sequence = fields.Integer(string='Secuencia', default=10)
    
    # Descripción de la línea de incentivo
    name = fields.Char(string='Nombre Incentivo', required=True)
    description = fields.Char(string='Descripción', help='Descripción del incentivo aplicado al viaje')
    
    # ==================== RELACIONES PRINCIPALES ====================
    # Relación con el viaje al que pertenece el incentivo
    travel_id = fields.Many2one('gestion.viaje', string='Viaje', required=True, ondelete='cascade')
    
    # Relación con el incentivo configurado
    incentive_id = fields.Many2one('gestion.incentivo', string='Incentivo', required=True)
    
    # ==================== CAMPOS RELACIONADOS ====================
    # Campos relacionados con el incentivo configurado
    type_vehicle = fields.Many2one(related='incentive_id.type_vehicle', string='Tipo de Vehículo', store=True)
    km_min = fields.Float(related='incentive_id.km_min_incentive', string='Kilómetros Mínimos', store=True)
    km_max = fields.Float(related='incentive_id.km_max_incentive', string='Kilómetros Máximos', store=True)
    amount = fields.Float(related='incentive_id.amount_incentive', string='Monto del Incentivo', store=True, digits=(16, 4))
    currency_id = fields.Many2one(related='incentive_id.currency_id', string='Moneda', store=True)
    
    # ==================== CAMPOS CALCULADOS ====================
    # Kilómetros alcanzados en el viaje
    km_achieved = fields.Float(string='Kilómetros Alcanzados', compute='_compute_km_achieved', store=True)
    
    # Monto del incentivo ganado basado en los kilómetros alcanzados
    incentive_earned = fields.Float(string='Incentivo Pagado', compute='_compute_incentive_earned', store=True)
    
    # ==================== CAMPOS DE FACTURACIÓN ====================
    # Control de facturación del incentivo
    invoiced = fields.Boolean(string='Facturado', default=False)
    
    # Cuenta contable para la facturación
    account_id = fields.Many2one(string='Cuentas Contables', related='incentive_id.account_id', store=True, readonly=True)

    account_incentive_id = fields.Many2one(
        'account.account',
        string='Cuenta Contable',
        compute='_compute_account_incentive_id',
        store=True,
        readonly=False,
    )

    product_id = fields.Many2one(
        'product.product',
        string='Tipo de Servicio/Producto',
        domain=[('type', '=', 'service')],
        required=True,
        help='Selecciona el servicio o producto a facturar para este destino.'
    )

    @api.depends('travel_id.distance_traveled')
    def _compute_km_achieved(self):
        """
        Calcula los kilómetros alcanzados en el viaje.
        
        Este método toma los kilómetros recorridos del viaje asociado
        y los asigna como kilómetros alcanzados para el incentivo.
        Si no hay kilómetros registrados, asigna 0.0.
        """
        for line in self:
            line.km_achieved = line.travel_id.distance_traveled or 0.0

    @api.depends('amount')
    def _compute_incentive_earned(self):
        """
        Calcula el incentivo ganado basado en el monto del incentivo.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambia el monto del incentivo
        2. Asigna el mismo valor del campo amount al campo incentive_earned
        """
        for record in self:
            record.incentive_earned = record.amount

    @api.onchange('incentive_id')
    def _onchange_incentive_id(self):
        if self.incentive_id:
            self.name = self.incentive_id.name

    @api.model
    def create(self, vals):
        if vals.get('incentive_id') and not vals.get('name'):
            incentivo = self.env['gestion.incentivo'].browse(vals['incentive_id'])
            vals['name'] = incentivo.name
        return super().create(vals)

    @api.depends('product_id.property_account_expense_id', 'product_id.categ_id.property_account_expense_categ_id')
    def _compute_account_incentive_id(self):
        for record in self:
            account = False
            if record.product_id and record.product_id.categ_id and record.product_id.categ_id.property_account_expense_categ_id:
                account = record.product_id.categ_id.property_account_expense_categ_id.id
            elif record.product_id and record.product_id.property_account_expense_id:
                account = record.product_id.property_account_expense_id.id
            record.account_incentive_id = account

