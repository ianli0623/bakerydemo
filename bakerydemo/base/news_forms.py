from django.core.exceptions import ValidationError
from wagtail.admin.forms import WagtailAdminModelForm


class BilingualNewsForm(WagtailAdminModelForm):
    def _post_clean(self):
        super()._post_clean()
        if "action-publish" in self.data and not self._errors:
            try:
                self.instance.validate_for_publication()
            except ValidationError as error:
                self._update_errors(error)
