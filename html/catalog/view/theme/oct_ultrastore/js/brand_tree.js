// Category tree on brand pages: expand sections, reveal the rest of a list, open the panel on phones
(function () {
	var root = document.getElementById('brand-tree');

	if (!root) {
		return;
	}

	root.addEventListener('click', function (e) {
		var button = e.target.closest('button');

		if (!button) {
			return;
		}

		if (button.classList.contains('brand-tree-toggle')) {
			button.setAttribute('aria-expanded', button.closest('.brand-tree-item').classList.toggle('is-open'));
		} else if (button.classList.contains('brand-tree-open')) {
			button.setAttribute('aria-expanded', root.classList.toggle('is-shown'));
		} else {
			button.closest('.brand-tree-list').classList.add('is-full');
		}
	});
})();
