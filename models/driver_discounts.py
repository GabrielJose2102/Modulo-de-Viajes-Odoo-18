from odoo import models, fields, api

class TravelExpenseLine(models.Model):
    _name = 'driver.discount.line'
    _description = 'Línea de descuento de conductor'
    _order = 'sequence'

    travel_id = fields.Many2one('gestion.viaje', string='Referencia del Viaje', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Secuencia', default=10)

    product_id = fields.Many2one(
        'product.product', 
        string='Producto', 
        domain=[('type', '=', 'service')],
        required=True,
        tracking=True,
    )
    name = fields.Text(string='Motivo de Descuento', required=True)
    product_qty = fields.Float(string='Cantidad', digits='Product Unit of Measure', default=1.0)
    price_unit = fields.Float(string='Monto Descuento', required=True, digits=(16, 4))
    #price_subtotal = fields.Float(string='Subtotal', digits=(16, 4), compute='_compute_amount', store=True)
    currency_id = fields.Many2one('res.currency', related='travel_id.currency_id', store=True, readonly=True)

    #########################################################################################################################################
    # Supongamos que el producto tiene una cuenta contable asociada directamente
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

    ########################################################################################################################################            
    invoiced = fields.Boolean(string='Descuento Facturado', default=False)

    taxes_id = fields.Many2many('account.tax', string='Impuestos')
    discount = fields.Float(string='Descuento (%)', digits='Discount', default=0.0)

    company_id = fields.Many2one('res.company', related='travel_id.company_id', store=True, readonly=True)
    state = fields.Selection(related='travel_id.estado_viaje', store=True, readonly=True)

    #factura de cliente relacionada
    invoice_id = fields.Many2one('account.move', string='Factura de Cliente', readonly=True, domain=[('move_type', '=', 'out_invoice')])

    #linea para nota de credito
    credit_note_line = fields.Boolean(string='Descuento Incentivo', default=False)

    invoice_discount_incentive_ids = fields.Many2one(
        'account.move',
        string='Facturas de Incentivo Relacionada',
        readonly=False,
        tracking=True,
        domain=[('move_type', '=', 'in_invoice'), ('state', '=', 'posted')]
    )

    

    # Supongamos que el producto tiene una cuenta contable asociada directamente
    #account_id = fields.Many2one('account.account', string='Cuenta Contable', related='product_id.property_account_expense_id')