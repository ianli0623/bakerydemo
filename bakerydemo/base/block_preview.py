class BlockStylePreviewMixin:
    """Native picker previews use public, static examples rather than site content."""

    preview_kind = None

    def get_preview_template(self, value, context=None):
        return "base/preview/block_styles.html"

    def get_preview_context(self, value, parent_context=None):
        context = dict(super().get_preview_context(value, parent_context))
        context["style_preview_template"] = (
            f"base/preview/blocks/{self.preview_kind}.html"
        )
        return context
