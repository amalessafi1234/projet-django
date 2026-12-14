from django.test import TestCase
from leave_leisure.models import LeaveBalance, User, LeaveType

class LeaveBalanceTestCase(TestCase):
    def setUp(self):
        user = User.objects.create(username="testuser", role="employee")
        leave_type = LeaveType.objects.create(name="Annual", description="Annual leave", max_days=20)
        LeaveBalance.objects.create(user=user, leave_type=leave_type)

    def test_leave_balance_exists(self):
        balances = LeaveBalance.objects.all()
        print("LeaveBalances found:", list(balances))
        self.assertGreater(balances.count(), 0, "No LeaveBalance objects found!")