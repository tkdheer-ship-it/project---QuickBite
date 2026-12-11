const KEY = "quickbite-cart";
export function getCart() {
  let cart;
  try {
    cart = JSON.parse(localStorage.getItem(KEY));
  } catch {
    cart = null;
  }
  if (!cart || !Array.isArray(cart.items))
    return { restaurant_id: null, items: [] };

  return cart;
}
export function saveCart(cart) {
  localStorage.setItem(KEY, JSON.stringify(cart));
}
export function getCartCount() {
  return getCart().items.reduce((n, x) => n + x.quantity, 0);
}
export function getCartTotal() {
  return getCart().items.reduce((n, x) => n + x.price * x.quantity, 0);
}
export function addToCart(item, restaurantId) {
  let cart = getCart();
  if (cart.restaurant_id && cart.restaurant_id !== restaurantId) {
    if (
      !confirm(
        "Your cart has items from another restaurant. Clear it and add this item?",
      )
    )
      return false;
    cart = { restaurant_id: null, items: [] };
  }
  cart.restaurant_id = restaurantId;
  const found = cart.items.find((x) => x.id === item.id);
  if (found) found.quantity++;
  else cart.items.push({ ...item, quantity: 1 });
  saveCart(cart);
  return true;
}
export function updateCartQuantity(id, quantity) {
  const cart = getCart();
  const item = cart.items.find((x) => x.id === id);
  if (item) item.quantity = Number(quantity);
  cart.items = cart.items.filter((x) => x.quantity > 0);
  if (!cart.items.length) cart.restaurant_id = null;
  saveCart(cart);
}
export const increaseQuantity = (id) => {
  const c = getCart();
  const i = c.items.find((x) => x.id === id);
  if (i) updateCartQuantity(id, i.quantity + 1);
};
export const decreaseQuantity = (id) => {
  const c = getCart();
  const i = c.items.find((x) => x.id === id);
  if (i) updateCartQuantity(id, i.quantity - 1);
};
export function removeFromCart(id) {
  updateCartQuantity(id, 0);
}
export function clearCart() {
  saveCart({ restaurant_id: null, items: [] });
}
