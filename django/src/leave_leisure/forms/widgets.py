from django import forms
from django.utils.safestring import mark_safe

class IconSelectWidget(forms.Select):
    def render(self, name, value, attrs=None, renderer=None):
        base = super().render(name, value, attrs, renderer)
        preview = f'''
            <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/5.15.4/css/all.min.css">
            <div style="margin-top:10px;">
                <strong>Preview:</strong> <i id="icon-preview" class="fas {value or 'fa-calendar'}" style="margin-left:10px;"></i>
            </div>
            <script>
                document.addEventListener("DOMContentLoaded", function() {{
                    const select = document.querySelector("select[name='{name}']");
                    const preview = document.getElementById("icon-preview");
                    if (select && preview) {{
                        select.addEventListener("change", function() {{
                            preview.className = "fas " + this.value;
                        }});
                    }}
                }});
            </script>
        '''
        return mark_safe(base + preview)