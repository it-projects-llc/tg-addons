from odoo import Command
from odoo.tests.common import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestDuplicateToFiscalCompany(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls, chart_template_ref=None):
        super().setUpClass(chart_template_ref=chart_template_ref)

        cls.company = cls.company_data["company"]
        # Same chart template as the first company, so that records of both
        # companies can be matched with each other
        cls.fiscal_company_data = cls.setup_company_data(
            "Fiscal Company", chart_template=cls.company.chart_template
        )
        cls.fiscal_company = cls.fiscal_company_data["company"]

        cls.company.fiscal_company = cls.fiscal_company

        cls.payment_term, cls.fiscal_payment_term = cls.env[
            "account.payment.term"
        ].create(
            [
                {"name": "Test payment term", "company_id": company.id}
                for company in (cls.company, cls.fiscal_company)
            ]
        )
        cls.partner_a.property_payment_term_id = cls.payment_term

        cls.bank_account, cls.fiscal_bank_account = cls.env["res.partner.bank"].create(
            [
                {
                    "acc_number": f"TEST-{company.id}",
                    "partner_id": company.partner_id.id,
                    # Invoices with untrusted bank accounts cannot be posted
                    "allow_out_payment": True,
                }
                for company in (cls.company, cls.fiscal_company)
            ]
        )

        cls.company.write(
            {
                "fiscal_company_mapping_account": cls._prepare_mapping(
                    "account.account", "account", ["code"]
                ),
                "fiscal_company_mapping_journal": cls._prepare_mapping(
                    "account.journal", "journal", ["code"]
                ),
                "fiscal_company_mapping_tax": cls._prepare_mapping(
                    "account.tax", "tax", ["name", "type_tax_use"]
                ),
                "fiscal_company_mapping_payment_term": [
                    Command.create(
                        {
                            "payment_term_from": cls.payment_term.id,
                            "payment_term_to": cls.fiscal_payment_term.id,
                        }
                    )
                ],
                "fiscal_company_mapping_bank_account": [
                    Command.create(
                        {
                            "bank_account_from": cls.bank_account.id,
                            "bank_account_to": cls.fiscal_bank_account.id,
                        }
                    )
                ],
            }
        )

    @classmethod
    def _prepare_mapping(cls, model, field_prefix, key_fields):
        """Match records of both companies having the same values in key_fields"""

        def get_key(record):
            return tuple(record[field] for field in key_fields)

        Model = cls.env[model]
        fiscal_records = {
            get_key(record): record
            for record in Model.search([("company_id", "=", cls.fiscal_company.id)])
        }
        return [
            Command.create(
                {
                    f"{field_prefix}_from": record.id,
                    f"{field_prefix}_to": fiscal_records[get_key(record)].id,
                }
            )
            for record in Model.search([("company_id", "=", cls.company.id)])
            if get_key(record) in fiscal_records
        ]

    def _get_mapped(self, field_prefix, records):
        """Return fiscal company counterparts, failing if any record is not mapped"""
        mappings = self.company[f"fiscal_company_mapping_{field_prefix}"].filtered(
            lambda mapping: mapping[f"{field_prefix}_from"] in records
        )
        self.assertTrue(records)
        self.assertEqual(mappings[f"{field_prefix}_from"], records)
        self.assertEqual(mappings.company_from, self.company)
        self.assertEqual(mappings.company_to, self.fiscal_company)
        return mappings[f"{field_prefix}_to"]

    def test_duplicate_customer_invoice(self):
        invoice = self.init_invoice(
            "out_invoice",
            products=self.product_a,
            amounts=[250.0],
            taxes=self.tax_sale_a,
            company=self.company,
            post=True,
        )
        self.assertEqual(invoice.company_id, self.company)
        self.assertEqual(len(invoice.invoice_line_ids), 2)

        # Everything used in the invoice must be covered by the mappings
        fiscal_accounts = self._get_mapped("account", invoice.line_ids.account_id)
        fiscal_journal = self._get_mapped("journal", invoice.journal_id)
        fiscal_taxes = self._get_mapped("tax", invoice.line_ids.tax_ids)
        fiscal_payment_term = self._get_mapped(
            "payment_term", invoice.invoice_payment_term_id
        )
        fiscal_bank_account = self._get_mapped("bank_account", invoice.partner_bank_id)
        for fiscal_records in (fiscal_accounts, fiscal_journal, fiscal_taxes):
            self.assertEqual(fiscal_records.company_id, self.fiscal_company)

        moves_domain = [
            ("company_id", "in", (self.company + self.fiscal_company).ids),
        ]
        moves_before = self.env["account.move"].search(moves_domain)

        action = invoice.with_context(
            allowed_company_ids=self.company.ids
        )._action_duplicate_to_fiscal_company()

        new_invoice = self.env["account.move"].search(moves_domain) - moves_before
        self.assertEqual(len(new_invoice), 1)
        self.assertEqual(action["res_id"], new_invoice.id)
        self.assertEqual(invoice.duplicated_fiscal_invoice, new_invoice)
        self.assertEqual(invoice.company_id, self.company)

        self.assertEqual(new_invoice.move_type, "out_invoice")
        self.assertEqual(new_invoice.company_id, self.fiscal_company)
        self.assertEqual(new_invoice.partner_id, invoice.partner_id)
        self.assertEqual(new_invoice.journal_id, fiscal_journal)
        self.assertEqual(new_invoice.line_ids.account_id, fiscal_accounts)
        self.assertEqual(new_invoice.line_ids.tax_ids, fiscal_taxes)
        self.assertEqual(new_invoice.invoice_payment_term_id, fiscal_payment_term)
        self.assertEqual(new_invoice.partner_bank_id, fiscal_bank_account)
        self.assertEqual(len(new_invoice.invoice_line_ids), 2)
        self.assertEqual(new_invoice.amount_untaxed, invoice.amount_untaxed)
        self.assertEqual(new_invoice.amount_tax, invoice.amount_tax)
        self.assertEqual(new_invoice.amount_total, invoice.amount_total)
