from rest_framework.authentication import TokenAuthentication
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model

User = get_user_model()


class EmailBackend(ModelBackend):
	"""
	Custom authentication backend that allows users to log in using their email address.
	"""
	def authenticate(self, request, username=None, password=None, **kwargs):
		if username is None:
			username = kwargs.get('email')
		if username is None or password is None:
			return None
		
		user = None
		try:
			# Try to find user by email (case-insensitive)
			user = User.objects.get(email__iexact=username)
		except User.DoesNotExist:
			# Try to find user by username as fallback
			try:
				user = User.objects.get(username=username)
			except User.DoesNotExist:
				return None
		except User.MultipleObjectsReturned:
			# If multiple users found, get the first one
			user = User.objects.filter(email__iexact=username).first()
		
		if user is None:
			return None
		
		if user.check_password(password) and self.user_can_authenticate(user):
			return user
		return None


class BearerTokenAuthentication(TokenAuthentication):
	keyword = 'Bearer'

