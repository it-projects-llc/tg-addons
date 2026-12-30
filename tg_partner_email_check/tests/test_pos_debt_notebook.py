from unittest import SkipTest

from odoo.tests import TransactionCase, tagged

DEBT_MODULES = ("pos_debt_notebook", "itp_pos_debt_notebook")


# post_install: debt modules are not in dependencies, so they may be loaded later
@tagged("post_install", "-at_install")
class TestPosDebtNotebook(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not cls.env["ir.module.module"].search_count(
            [("name", "in", DEBT_MODULES), ("state", "=", "installed")]
        ):
            raise SkipTest(f"None of {DEBT_MODULES} is installed")

        cls.env.company.partner_email_check_filter_duplicates = False

        debt_account = cls.env["account.account"].create(
            {
                "name": "Test Debt",
                "code": "XTGDEBT",
                "account_type": "asset_current",
            }
        )
        debt_journal = cls.env["account.journal"].create(
            {
                "name": "Test Credits",
                "code": "TGCRD",
                "type": "general",
                "default_account_id": debt_account.id,
            }
        )
        cls.debt_payment_method = cls.env["pos.payment.method"].create(
            {
                "name": "Test Credits",
                "debt": True,
                "split_transactions": True,
                "journal_id": debt_journal.id,
            }
        )

    def _create_contact(self, name, email, credit):
        contact = self.env["res.partner"].create(
            {"name": name, "email": email, "type": "contact"}
        )
        self.env["pos.credit.update"].create(
            {
                "partner_id": contact.id,
                "payment_method_id": self.debt_payment_method.id,
                "balance": credit,
                "state": "confirm",
            }
        )
        return contact

    def test_signup_links_user_to_contact_with_highest_credit(self):
        email = "signup-credit@example.com"
        # The richest contact is neither the first nor the last created one,
        # so it can't be selected just because of the records order
        contacts = self.env["res.partner"]
        for number, credit in enumerate((10, 50, 40), start=1):
            contacts += self._create_contact(f"Contact {number}", email, credit)
        self.env.flush_all()
        contacts.invalidate_recordset(["credit_balance"])
        self.assertEqual(contacts.mapped("credit_balance"), [10, 50, 40])

        user = self.env["res.users"]._signup_create_user(
            {"name": email, "login": email}
        )

        self.assertEqual(user.partner_id, contacts[1])
