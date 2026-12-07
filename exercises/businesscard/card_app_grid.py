from __future__ import annotations

import calendar
import datetime
import html
import re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QValidator
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextBrowser,
)


MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def compute_age(
    year: int,
    month: int,
    day: int,
    today: datetime.date | None = None,
) -> int | None:
    """Compute age in full years from a DOB and reference date.

    Returns None if the DOB is in the future relative to `today`.
    """
    if today is None:
        today = datetime.date.today()
    dob = datetime.date(year, month, day)
    if dob > today:
        return None
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class PhoneValidator(QValidator):
    """Validator for US-style 10-digit phone numbers (3-digit area code + 7-digit number).

    Accepted complete formats include:
    - 2065551234
    - 206-555-1234 / 206 555 1234
    - 206-5551234 / 206 5551234
    - (206) 555-1234 / (206)555-1234 / (206) 5551234
    """

    ALLOWED_CHARS = re.compile(r"^[0-9()\-\s]*$")
    FULL_PATTERN = re.compile(
        r"^(?:\(\d{3}\)[- ]?\d{3}[- ]?\d{4}|\d{3}(?:[- ]\d{7}|[- ]\d{3}[- ]\d{4}|\d{7}))$"
    )

    def validate(self, input_str: str, pos: int):
        if input_str == "":
            return (QValidator.State.Intermediate, input_str, pos)

        if not self.ALLOWED_CHARS.match(input_str):
            return (QValidator.State.Invalid, input_str, pos)

        # Reject invalid leading characters or consecutive separators
        if input_str[0] in "- )":
            return (QValidator.State.Invalid, input_str, pos)
        if re.search(r"[- ]{2,}", input_str):
            return (QValidator.State.Invalid, input_str, pos)

        # Parentheses rules: at most one '(' at index 0, and at most one ')' after it
        if input_str.count("(") > 1 or input_str.count(")") > 1:
            return (QValidator.State.Invalid, input_str, pos)
        if "(" in input_str and input_str.index("(") != 0:
            return (QValidator.State.Invalid, input_str, pos)
        if ")" in input_str:
            if "(" not in input_str:
                return (QValidator.State.Invalid, input_str, pos)
            close_idx = input_str.index(")")
            inside = input_str[1:close_idx]
            if inside and (not inside.isdigit() or len(inside) > 3):
                return (QValidator.State.Invalid, input_str, pos)
        elif "(" in input_str:
            # Disallow 4+ consecutive digits immediately after '(' (area code is 3 digits)
            if re.match(r"^\(\d{4}", input_str):
                return (QValidator.State.Invalid, input_str, pos)
            if len(input_str) > 1 and input_str[1] in "- ":
                return (QValidator.State.Invalid, input_str, pos)

        digits = re.sub(r"\D", "", input_str)
        if len(digits) > 10:
            return (QValidator.State.Invalid, input_str, pos)

        if len(digits) == 10 and self.FULL_PATTERN.match(input_str):
            return (QValidator.State.Acceptable, input_str, pos)

        return (QValidator.State.Intermediate, input_str, pos)

    def fixup(self, input_str: str) -> str:
        digits = re.sub(r"\D", "", input_str)
        if len(digits) == 10:
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        return input_str


class CardApp(QFrame):

    def __init__(self):
        super().__init__()
        self.initUI()
        self.set_defaults()
        self.show()

    def initUI(self):

        self.resize(720, 340)
        self.move(300, 200)

        self.setWindowTitle('Business Card App')

        # add objects
        lyt = QGridLayout(self)
        lyt.setHorizontalSpacing(12)
        lyt.setVerticalSpacing(8)

        # .. row 0: Name
        LB_name = QLabel("Name:")
        lyt.addWidget(LB_name, 0, 0)

        self.LE_name = QLineEdit()
        self.LE_name.setPlaceholderText("Full name")
        lyt.addWidget(self.LE_name, 0, 1)

        # .. row 1: Address
        LB_address = QLabel("Address:")
        lyt.addWidget(LB_address, 1, 0)

        self.LE_address = QLineEdit()
        self.LE_address.setPlaceholderText("Street address")
        lyt.addWidget(self.LE_address, 1, 1)

        # .. row 2: City
        LB_city = QLabel("City:")
        lyt.addWidget(LB_city, 2, 0)

        self.LE_city = QLineEdit()
        self.LE_city.setPlaceholderText("City")
        lyt.addWidget(self.LE_city, 2, 1)

        # .. row 3: ZIP
        LB_zip = QLabel("ZIP:")
        lyt.addWidget(LB_zip, 3, 0)

        self.LE_zip = QLineEdit()
        self.LE_zip.setPlaceholderText("ZIP code")
        lyt.addWidget(self.LE_zip, 3, 1)

        # .. row 4: Phone (with PhoneValidator)
        LB_phone = QLabel("Phone:")
        lyt.addWidget(LB_phone, 4, 0)

        self.LE_phone = QLineEdit()
        self.LE_phone.setPlaceholderText("(206) 555-1234")
        self.LE_phone.setToolTip("Enter a 10-digit phone number (3-digit area code + 7-digit number)")
        self.phone_validator = PhoneValidator(self.LE_phone)
        self.LE_phone.setValidator(self.phone_validator)
        lyt.addWidget(self.LE_phone, 4, 1)

        # .. row 5: Email
        LB_email = QLabel("Email:")
        lyt.addWidget(LB_email, 5, 0)

        self.LE_email = QLineEdit()
        self.LE_email.setPlaceholderText("name@example.com")
        lyt.addWidget(self.LE_email, 5, 1)

        # .. row 6: Date of Birth (Year, Month, Day QComboBoxes)
        LB_dob = QLabel("DOB:")
        lyt.addWidget(LB_dob, 6, 0)

        dob_lyt = QHBoxLayout()
        dob_lyt.setSpacing(6)

        today = datetime.date.today()

        self.CB_year = QComboBox()
        self.CB_year.setToolTip("Birth Year")
        for yr in range(today.year, 1899, -1):
            self.CB_year.addItem(str(yr), yr)

        self.CB_month = QComboBox()
        self.CB_month.setToolTip("Birth Month")
        for idx, m_name in enumerate(MONTH_NAMES, start=1):
            self.CB_month.addItem(m_name, idx)

        self.CB_day = QComboBox()
        self.CB_day.setToolTip("Birth Day")
        self._populate_days(today.year, 1)

        dob_lyt.addWidget(self.CB_year, 2)
        dob_lyt.addWidget(self.CB_month, 2)
        dob_lyt.addWidget(self.CB_day, 1)
        lyt.addLayout(dob_lyt, 6, 1)

        # .. row 7: Print button
        self.PB_print = QPushButton("Print")
        lyt.addWidget(self.PB_print, 7, 0, 1, 2)

        # add a viewer spanning all rows
        self.viewer = QTextBrowser()
        self.viewer.setMinimumWidth(300)
        lyt.addWidget(self.viewer, 0, 2, 8, 1)

        lyt.setColumnStretch(0, 0)
        lyt.setColumnStretch(1, 2)
        lyt.setColumnStretch(2, 3)

        # connect signals
        self.PB_print.clicked.connect(self.on_print_clicked)
        self.LE_name.textChanged.connect(self.update_card)
        self.LE_address.textChanged.connect(self.update_card)
        self.LE_city.textChanged.connect(self.update_card)
        self.LE_zip.textChanged.connect(self.update_card)
        self.LE_email.textChanged.connect(self.update_card)
        self.LE_phone.textChanged.connect(self.on_phone_changed)
        self.LE_phone.editingFinished.connect(self.on_phone_finished)

        self.CB_year.currentIndexChanged.connect(self.on_dob_year_month_changed)
        self.CB_month.currentIndexChanged.connect(self.on_dob_year_month_changed)
        self.CB_day.currentIndexChanged.connect(self.update_card)

    def set_defaults(self):
        # Default DOB to 2000-01-01
        default_year_idx = self.CB_year.findData(2000)
        if default_year_idx >= 0:
            self.CB_year.setCurrentIndex(default_year_idx)
        self.CB_month.setCurrentIndex(0)
        self._populate_days(self.selected_year(), self.selected_month(), preserve_day=1)
        self.update_card()

    def selected_year(self) -> int:
        return int(self.CB_year.currentData())

    def selected_month(self) -> int:
        return int(self.CB_month.currentData())

    def selected_day(self) -> int:
        data = self.CB_day.currentData()
        return int(data) if data is not None else 1

    def _populate_days(self, year: int, month: int, preserve_day: int | None = None):
        max_days = calendar.monthrange(year, month)[1]
        if preserve_day is None:
            preserve_day = self.selected_day()
        target_day = min(max(preserve_day, 1), max_days)

        self.CB_day.blockSignals(True)
        self.CB_day.clear()
        for d in range(1, max_days + 1):
            self.CB_day.addItem(f"{d:02d}", d)
        self.CB_day.setCurrentIndex(target_day - 1)
        self.CB_day.blockSignals(False)

    def on_dob_year_month_changed(self):
        self._populate_days(self.selected_year(), self.selected_month())
        self.update_card()

    def on_phone_changed(self, text: str):
        if text == "":
            self.LE_phone.setStyleSheet("")
        elif self.LE_phone.hasAcceptableInput():
            self.LE_phone.setStyleSheet(
                "QLineEdit { border: 1px solid #2e7d32; border-radius: 4px; "
                "padding: 2px 4px; background-color: #ffffff; }"
            )
        else:
            self.LE_phone.setStyleSheet(
                "QLineEdit { border: 1px solid #c62828; border-radius: 4px; "
                "padding: 2px 4px; background-color: #fff8f8; }"
            )
        self.update_card()

    def on_phone_finished(self):
        text = self.LE_phone.text()
        if text and self.LE_phone.hasAcceptableInput():
            formatted = self.phone_validator.fixup(text)
            if formatted != text:
                self.LE_phone.setText(formatted)
        self.update_card()

    def _collect_card_fields(self) -> dict[str, str]:
        name = self.LE_name.text().strip()
        address = self.LE_address.text().strip()
        city = self.LE_city.text().strip()
        zip_code = self.LE_zip.text().strip()
        email = self.LE_email.text().strip()

        raw_phone = self.LE_phone.text().strip()
        if raw_phone == "":
            phone = ""
        elif self.LE_phone.hasAcceptableInput():
            phone = self.phone_validator.fixup(raw_phone)
        else:
            phone = "(incomplete: need 10 digits)"

        if city and zip_code:
            city_zip = f"{city}, {zip_code}"
        else:
            city_zip = city or zip_code

        age = compute_age(self.selected_year(), self.selected_month(), self.selected_day())
        age_str = str(age) if age is not None else "Invalid DOB (future date)"

        return {
            "name": name,
            "address": address,
            "city_zip": city_zip,
            "phone": phone,
            "email": email,
            "age": age_str,
        }

    def build_card_text(self) -> str:
        fields = self._collect_card_fields()
        return (
            f"Name:    {fields['name']}\n"
            f"Address: {fields['address']}\n"
            f"City:    {fields['city_zip']}\n"
            f"Phone:   {fields['phone']}\n"
            f"Email:   {fields['email']}\n"
            f"Age:     {fields['age']}"
        )

    def build_card_html(self) -> str:
        fields = {k: html.escape(v) for k, v in self._collect_card_fields().items()}
        title_name = fields["name"] or "Business Card Preview"
        return f"""
        <div style="font-family: 'Segoe UI', Arial, sans-serif; margin: 10px; color: #1f2937;">
            <h2 style="margin: 0 0 4px 0; color: #111827;">{title_name}</h2>
            <hr style="color: #2563eb;" />
            <table cellspacing="6" cellpadding="2" style="font-size: 10.5pt;">
                <tr><td style="font-weight: 600; color: #4b5563; padding-right: 12px;">Name:</td><td>{fields['name']}</td></tr>
                <tr><td style="font-weight: 600; color: #4b5563; padding-right: 12px;">Address:</td><td>{fields['address']}</td></tr>
                <tr><td style="font-weight: 600; color: #4b5563; padding-right: 12px;">City:</td><td>{fields['city_zip']}</td></tr>
                <tr><td style="font-weight: 600; color: #4b5563; padding-right: 12px;">Phone:</td><td>{fields['phone']}</td></tr>
                <tr><td style="font-weight: 600; color: #4b5563; padding-right: 12px;">Email:</td><td>{fields['email']}</td></tr>
                <tr><td style="font-weight: 600; color: #4b5563; padding-right: 12px;">Age:</td><td>{fields['age']}</td></tr>
            </table>
        </div>
        """

    def update_card(self):
        self.viewer.setHtml(self.build_card_html())

    def create_print_dialog(self) -> QMessageBox:
        msg = QMessageBox(self)
        msg.setWindowTitle("Business Card")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setTextFormat(Qt.TextFormat.PlainText)
        msg.setFont(QFont("Consolas", 10))
        msg.setText(self.build_card_text())
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        return msg

    def on_print_clicked(self):
        self.update_card()
        msg = self.create_print_dialog()
        msg.exec()
