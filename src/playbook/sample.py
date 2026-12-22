# ruff: noqa: E501
"""A deliberately hostile synthetic MSA for the tests and the quick start (`playbook sample`).

It is kept here, not as a document file, because an assistant looking for "the contract" picked
up the sample file from the installed skill and reviewed it instead of the user's contract.
"""

SAMPLE_MSA = """\
SYNTHETIC SAMPLE for testing playbook-as-code. This is not a real contract, and it is not yours.

MASTER SUBSCRIPTION AGREEMENT

This Master Subscription Agreement is made between Acme Cloud Pte. Ltd. ("Supplier") and
Beta Manufacturing Pte. Ltd. ("Customer").

1. Definitions
1.1 "Fees" means the subscription fees set out in an Order Form.
1.2 "Personal Data" has the meaning given in the Personal Data Protection Act 2012.

2. Subscription
2.1 The Supplier grants the Customer a non-exclusive, non-transferable right to access and use the Service during the Term.

3. Fees and Payment
3.1 The Supplier shall invoice the Customer annually in advance. Invoices are payable within sixty (60) days of receipt.
3.2 The Supplier may charge interest on late payment at 8% per annum.

4. Service Levels
4.1 The Supplier shall use reasonable endeavours to make the Service available 99.0% of the time in each calendar month.
4.2 The Customer's sole and exclusive remedy for any failure to meet the service level shall be the Service Credits in Schedule 2.

5. Data Protection
5.1 The Supplier shall process Personal Data only on the documented instructions of the Customer and shall notify the Customer immediately upon becoming aware of any actual or suspected unauthorised access to Personal Data.
5.2 The Supplier shall not engage any sub-processor without the prior written consent of the Customer.

6. Intellectual Property
6.1 The Supplier shall indemnify the Customer against all losses arising from any claim that the Service infringes any third party's intellectual property rights anywhere in the world.

7. Limitation of Liability
7.1 Neither party excludes liability for death or personal injury caused by negligence, or for fraud.
7.2 Subject to clause 7.1 and clause 7.3, the Supplier's total aggregate liability arising out of or in connection with this Agreement shall not exceed the Fees paid in the three (3) months preceding the event giving rise to the claim.
7.3 The limitation in clause 7.2 shall not apply to any breach of clause 5 (Data Protection) or clause 6 (Intellectual Property).
7.4 The Supplier shall not be liable for any indirect or consequential loss.

8. Term and Termination
8.1 This Agreement commences on the Effective Date and continues for thirty-six (36) months.
8.2 The Customer may terminate this Agreement for convenience at any time on thirty (30) days' written notice without liability for any remaining Fees.

9. General
9.1 Neither party may assign this Agreement without the other's prior written consent.
9.2 This Agreement is governed by the laws of the State of Delaware and the parties submit to the exclusive jurisdiction of the courts of Delaware.
"""
