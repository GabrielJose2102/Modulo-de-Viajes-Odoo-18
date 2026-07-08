from odoo import models, fields, api

class TravelExpenseLine(models.Model):
    _name = 'travel.expense.line'
    _description = 'Línea de Gasto de Viaje'
    _order = 'sequence'

    travel_id = fields.Many2one('gestion.viaje', string='Referencia del Viaje', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Secuencia', default=10)

    product_id = fields.Many2one(
        'product.product', 
        string='Producto', 
        domain=[('product_tmpl_id.x_esgasto', '=', True)], # Aca se añadio condicion nueva para que solo traiga los productos de gastos
        required=True
    )
    name = fields.Text(string='Descripción', required=True)
    product_qty = fields.Float(string='Cantidad', digits='Product Unit of Measure', default=1.0)
    price_unit = fields.Float(string='Precio Unitario', required=True, digits=(16, 4))
    price_subtotal = fields.Float(string='Subtotal', digits=(16, 4), compute='_compute_amount', store=True)
    currency_id = fields.Many2one('res.currency', related='travel_id.currency_id', store=True, readonly=True)

    # Supongamos que el producto tiene una cuenta contable asociada directamente
    account_id = fields.Many2one(
        'account.account',
        string='Cuenta Contable',
        compute='_compute_account_id',
        store=True,
        readonly=False,
    )
    invoiced = fields.Boolean(string='Facturado', default=False)

    taxes_id = fields.Many2many('account.tax', string='Impuestos')
    discount = fields.Float(string='Descuento (%)', digits='Discount', default=0.0)

    company_id = fields.Many2one('res.company', related='travel_id.company_id', store=True, readonly=True)
    state = fields.Selection(related='travel_id.estado_viaje', store=True, readonly=True)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for line in self:
            if line.product_id:
                # Traer costo desde product.template
                line.price_unit = line.product_id.product_tmpl_id.standard_price

    # Refuerzo en create
    @api.model
    def create(self, vals):
        if 'price_unit' not in vals and vals.get('product_id'):
            product = self.env['product.product'].browse(vals['product_id'])
            if product:
                vals['price_unit'] = product.product_tmpl_id.standard_price or 0.0
        return super(TravelExpenseLine, self).create(vals)

    # Refuerzo en write
    def write(self, vals):
        if 'price_unit' not in vals and vals.get('product_id'):
            product = self.env['product.product'].browse(vals['product_id'])
            if product:
                vals['price_unit'] = product.product_tmpl_id.standard_price or 0.0
        return super(TravelExpenseLine, self).write(vals)



    @api.depends('product_qty', 'price_unit', 'discount', 'taxes_id')
    def _compute_amount(self):
        for line in self:
            price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
            taxes = line.taxes_id.compute_all(price, line.currency_id, line.product_qty, product=line.product_id, partner=line.travel_id.cliente_id)
            line.price_subtotal = taxes['total_excluded']

    @api.depends('product_id.property_account_expense_id', 'product_id.categ_id.property_account_expense_categ_id')
    def _compute_account_id(self):
        for record in self:
            if record.product_id and record.product_id.property_account_expense_id:
                record.account_id = record.product_id.property_account_expense_id.id
            elif record.product_id and record.product_id.categ_id and record.product_id.categ_id.property_account_expense_categ_id:
                record.account_id = record.product_id.categ_id.property_account_expense_categ_id.id
            else:
                record.account_id = False