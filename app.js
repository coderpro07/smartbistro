document.addEventListener('DOMContentLoaded', function () {
    const qtyInputs = document.querySelectorAll('input[type="number"][name^="qty_"]');
    qtyInputs.forEach(function (input) {
        input.addEventListener('change', function () {
            if (parseInt(input.value || '0', 10) < 0) {
                input.value = 0;
            }
        });
    });
});
