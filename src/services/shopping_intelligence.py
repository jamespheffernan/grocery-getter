"""
Shopping intelligence service for product learning and smart recommendations.
Handles product state transitions, approval logic, and budget tracking.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from collections import defaultdict

from src.memory.claude_md_manager import ClaudeMDManager
from src.memory.schemas import Product, Order, OrderItem, User

logger = logging.getLogger(__name__)


class ShoppingIntelligence:
    """Provides intelligent shopping assistance with learning capabilities."""

    def __init__(self, memory_manager: ClaudeMDManager):
        """
        Initialize shopping intelligence service.

        Args:
            memory_manager: ClaudeMDManager instance for persistent memory
        """
        self.memory = memory_manager

    def analyze_shopping_list(
        self,
        items: List[Dict[str, any]],
        user_id: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Analyze a shopping list and provide recommendations.

        Args:
            items: List of items with name, price, quantity
            user_id: Optional user ID for personalized analysis

        Returns:
            Dictionary with:
                - auto_approved: List of items that can be auto-approved
                - needs_approval: List of items requiring user approval
                - budget_analysis: Budget variance info
                - recommendations: Suggestions for the user
        """
        auto_approved = []
        needs_approval = []
        total_price = 0.0

        for item in items:
            total_price += float(item.get('price', 0)) * item.get('quantity', 1)

            # Get product from memory
            product = self.memory.get_product(item['name'])

            approval_needed, reason = self._should_request_approval(item, product, user_id)

            item_with_context = {
                **item,
                'product_state': product.status if product else 'unknown',
                'approval_reason': reason
            }

            if approval_needed:
                needs_approval.append(item_with_context)
            else:
                auto_approved.append(item_with_context)

        # Budget analysis
        budget_analysis = self._analyze_budget(total_price)

        # Generate recommendations
        recommendations = self._generate_recommendations(
            auto_approved,
            needs_approval,
            budget_analysis
        )

        return {
            'auto_approved': auto_approved,
            'needs_approval': needs_approval,
            'budget_analysis': budget_analysis,
            'recommendations': recommendations,
            'total_price': total_price
        }

    def _should_request_approval(
        self,
        item: Dict,
        product: Optional[Product],
        user_id: Optional[str]
    ) -> Tuple[bool, Optional[str]]:
        """
        Determine if an item needs approval.

        Args:
            item: Item dictionary with name, price, quantity
            product: Product from memory (if exists)
            user_id: Optional user ID

        Returns:
            Tuple of (needs_approval: bool, reason: str)
        """
        price = float(item.get('price', 0))
        quantity = item.get('quantity', 1)
        item_name = item.get('name', '').lower()

        # New product - always needs approval
        if not product or product.status == 'unknown':
            return True, "New item - haven't bought this before"

        # Trying product - needs confirmation
        if product.status == 'trying':
            return True, "Still evaluating this item - confirm you want it again"

        # Disliked product - shouldn't be in cart!
        if product.status == 'disliked':
            return True, "Warning: This item is marked as disliked"

        # Check notes for any warnings (e.g., "Avoid: nitrates")
        if product.notes:
            notes_lower = product.notes.lower()
            # Check for "avoid" keywords in notes
            if 'avoid' in notes_lower:
                # Extract what to avoid
                import re
                avoid_match = re.search(r'avoid[:\s]+([^.]+)', notes_lower)
                if avoid_match:
                    avoid_items = avoid_match.group(1).strip()
                    # Check if any avoided item is in the product name
                    for avoid in avoid_items.split(','):
                        avoid = avoid.strip()
                        if avoid and avoid in item_name:
                            return True, f"Contains {avoid} - notes say to avoid this"

        # Check if brand has changed from last purchase
        if product.brand and product.brand.lower() not in item_name:
            return True, f"Different brand - you usually get {product.brand}"

        # Expensive item threshold
        if price > 15.0:
            return True, f"Expensive item (£{price:.2f})"

        # Check if price has changed significantly
        if product.typical_price:
            price_change = abs(price - product.typical_price) / product.typical_price
            if price_change > 0.30:  # 30% price change
                direction = "more" if price > product.typical_price else "less"
                return True, f"Price changed - £{price:.2f} instead of usual £{product.typical_price:.2f}"

        # Check if quantity is unusual
        if product.last_purchased:
            # TODO: Track typical quantities and flag unusual amounts
            pass

        # Approved or staple with normal quantity and price - auto-approve
        return False, None

    def calculate_actual_typical_spending(self, weeks: int = 8) -> Dict[str, any]:
        """
        Calculate actual typical weekly spending from order history.

        Args:
            weeks: Number of recent weeks to analyze

        Returns:
            Dictionary with spending statistics
        """
        from datetime import datetime, timedelta

        # Get recent order history
        all_orders = self.memory.get_order_history()

        if not all_orders:
            return {
                'typical_weekly': 90.0,
                'min_weekly': 90.0,
                'max_weekly': 90.0,
                'sample_size': 0,
                'confidence': 'low'
            }

        # Filter to recent orders within specified weeks
        cutoff_date = datetime.now() - timedelta(weeks=weeks)
        recent_orders = [o for o in all_orders if o.date >= cutoff_date]

        if not recent_orders:
            # Fall back to all orders
            recent_orders = all_orders[-10:] if len(all_orders) > 10 else all_orders

        # Calculate weekly totals
        weekly_totals = []
        current_week_start = None
        current_week_total = 0.0

        for order in sorted(recent_orders, key=lambda o: o.date):
            week_start = order.date - timedelta(days=order.date.weekday())

            if current_week_start is None:
                current_week_start = week_start

            if week_start == current_week_start:
                current_week_total += order.total
            else:
                if current_week_total > 0:
                    weekly_totals.append(current_week_total)
                current_week_start = week_start
                current_week_total = order.total

        # Add last week
        if current_week_total > 0:
            weekly_totals.append(current_week_total)

        if not weekly_totals:
            return {
                'typical_weekly': 90.0,
                'min_weekly': 90.0,
                'max_weekly': 90.0,
                'sample_size': 0,
                'confidence': 'low'
            }

        # Calculate statistics
        import statistics
        typical = statistics.mean(weekly_totals)
        min_spend = min(weekly_totals)
        max_spend = max(weekly_totals)

        # Confidence based on sample size
        if len(weekly_totals) >= 4:
            confidence = 'high'
        elif len(weekly_totals) >= 2:
            confidence = 'medium'
        else:
            confidence = 'low'

        logger.info(f"Calculated typical weekly spend: £{typical:.2f} from {len(weekly_totals)} weeks")

        return {
            'typical_weekly': typical,
            'min_weekly': min_spend,
            'max_weekly': max_spend,
            'sample_size': len(weekly_totals),
            'confidence': confidence,
            'recent_weeks': weekly_totals
        }

    def _analyze_budget(self, total_price: float) -> Dict[str, any]:
        """
        Analyze budget variance from typical spending.

        Args:
            total_price: Total price of current order

        Returns:
            Dictionary with budget analysis
        """
        # Get configured budget
        budget_config = self.memory.get_budget_config()
        configured_typical = budget_config.get('typical_weekly_spend', 90.0)

        # Calculate actual typical from history
        actual_stats = self.calculate_actual_typical_spending()

        # Use actual if confidence is medium or high, otherwise use configured
        if actual_stats['confidence'] in ['medium', 'high'] and actual_stats['sample_size'] >= 2:
            typical_spend = actual_stats['typical_weekly']
            using_actual = True
        else:
            typical_spend = configured_typical
            using_actual = False

        variance_pct = (total_price - typical_spend) / typical_spend if typical_spend > 0 else 0
        variance_amount = total_price - typical_spend

        # Determine severity level
        thresholds = budget_config.get('variance_threshold', {})
        notify_at = thresholds.get('notify_at', 0.10)
        confirm_at = thresholds.get('confirm_at', 0.25)
        review_at = thresholds.get('review_at', 0.50)

        if variance_pct >= review_at:
            level = 'review'
            message = f"⚠️ This week's order is £{total_price:.2f}, about £{variance_amount:.2f} more than your typical £{typical_spend:.2f}. This seems unusually high - want to review the list?"
        elif variance_pct >= confirm_at:
            level = 'confirm'
            message = f"ℹ️ This week's order is £{total_price:.2f}, about £{variance_amount:.2f} more than typical. Should I proceed?"
        elif variance_pct >= notify_at:
            level = 'notify'
            message = f"FYI: This week's order is slightly higher than usual (£{total_price:.2f} vs typical £{typical_spend:.2f})"
        elif variance_pct <= -notify_at:
            level = 'under'
            message = f"This week's order is lower than usual (£{total_price:.2f} vs typical £{typical_spend:.2f})"
        else:
            level = 'normal'
            message = f"This week's order is £{total_price:.2f}, typical for your weekly shop"

        return {
            'total': total_price,
            'typical': typical_spend,
            'variance_amount': variance_amount,
            'variance_pct': variance_pct,
            'level': level,
            'message': message,
            'using_actual_data': using_actual,
            'spending_stats': actual_stats if using_actual else None
        }

    def _generate_recommendations(
        self,
        auto_approved: List[Dict],
        needs_approval: List[Dict],
        budget_analysis: Dict
    ) -> List[str]:
        """
        Generate recommendations based on analysis.

        Args:
            auto_approved: List of auto-approved items
            needs_approval: List of items needing approval
            budget_analysis: Budget analysis results

        Returns:
            List of recommendation strings
        """
        recommendations = []

        # Budget recommendations
        if budget_analysis['level'] == 'review':
            recommendations.append("Consider reviewing expensive items or removing some non-essentials")

        # Product recommendations
        if len(needs_approval) > 5:
            recommendations.append(f"{len(needs_approval)} new items need approval - that's more than usual")

        return recommendations

    def record_order(self, order_data: Dict[str, any], store: str) -> Order:
        """
        Record an order and update product states.

        Args:
            order_data: Order data with items list
            store: Store name (e.g., 'ocado', 'tesco')

        Returns:
            Order object that was saved
        """
        # Create order items
        order_items = []
        for item in order_data.get('items', []):
            order_item = OrderItem(
                product_name=item['name'],
                quantity=item.get('quantity', 1),
                price=float(item['price'].replace('£', '')) if isinstance(item['price'], str) else item['price'],
                product_id=item.get('product_id')
            )
            order_items.append(order_item)

        # Create order
        order = Order(
            date=datetime.now(),
            store=store,
            items=order_items,
            total=order_data.get('total', 0.0),
            status='placed'
        )

        # Save to history
        self.memory.add_order(order)
        logger.info(f"Recorded order with {len(order_items)} items from {store}")

        # Update product states
        self._update_product_states(order_items)

        return order

    def _update_product_states(self, order_items: List[OrderItem]):
        """
        Update product states based on purchase.

        State transitions (simplified for Claude-native memory):
        - Purchase 1: unknown → trying (purchase_count = 1)
        - Purchase 2: trying → liked (purchase_count = 2)
        - Purchase 4: liked → staple (purchase_count = 4+)

        Note: Claude can also update these manually based on conversation.

        Args:
            order_items: List of items that were purchased
        """
        for item in order_items:
            product = self.memory.get_product(item.product_name)

            if not product:
                # New product - create with 'trying' state
                product = Product(
                    name=item.product_name,
                    status='trying',
                    purchase_count=1,
                    last_purchased=datetime.now(),
                    typical_price=item.price
                )
                logger.info(f"New product: {item.product_name} -> trying (purchase #1)")
            else:
                # Increment purchase count
                product.purchase_count += 1

                # State transitions based on purchase count
                old_status = product.status

                if product.status == 'trying' and product.purchase_count >= 2:
                    # Second purchase - move to liked
                    product.status = 'liked'
                    logger.info(f"Product {item.product_name}: trying -> liked (purchase #{product.purchase_count})")

                elif product.status == 'liked' and product.purchase_count >= 4:
                    # Fourth purchase - move to staple
                    product.status = 'staple'
                    logger.info(f"Product {item.product_name}: liked -> staple (purchase #{product.purchase_count})")

                # Update last purchased and price
                product.last_purchased = datetime.now()
                product.typical_price = item.price

            # Save product
            self.memory.save_product(product)

    def get_staples_needing_reorder(self) -> List[Tuple[Product, int]]:
        """
        Get staple items that need reordering based on time since last purchase.

        Returns:
            List of tuples (product, days_since_last_order)
        """
        staples = self.memory.get_staples()
        all_products = self.memory.get_all_products()
        needs_reorder = []

        for staple in staples:
            product = all_products.get(staple.name)
            if not product or not product.last_purchased:
                # Never ordered - add to list
                needs_reorder.append((product or Product(name=staple.name, status='staple'), 999))
                continue

            days_since = (datetime.now() - product.last_purchased).days
            reorder_threshold = staple.reorder_after_weeks * 7

            if days_since >= reorder_threshold:
                needs_reorder.append((product, days_since))

        return needs_reorder

    def request_feedback(self, order: Order) -> List[Product]:
        """
        Get list of products that need feedback after an order.

        Args:
            order: Order to request feedback for

        Returns:
            List of products in trying or unknown state that need rating
        """
        feedback_needed = []

        for item in order.items:
            product = self.memory.get_product(item.product_name)
            if product and product.status in ['trying', 'unknown']:
                feedback_needed.append(product)

        return feedback_needed

    def record_feedback(self, product_name: str, rating: str, feedback_notes: Optional[str] = None):
        """
        Record user feedback on a product.

        Args:
            product_name: Name of the product
            rating: 'loved', 'liked', 'ok', 'disliked'
            feedback_notes: Optional feedback notes
        """
        product = self.memory.get_product(product_name)

        if not product:
            logger.warning(f"Cannot record feedback for unknown product: {product_name}")
            return

        # Update product state based on rating
        if rating == 'loved':
            product.status = 'staple'
        elif rating == 'liked':
            product.status = 'liked'
        elif rating == 'ok':
            product.status = 'liked'
        elif rating == 'disliked':
            product.status = 'disliked'

        # Store notes if provided
        if feedback_notes:
            if product.notes:
                product.notes = f"{product.notes}. {feedback_notes}"
            else:
                product.notes = feedback_notes

        logger.info(f"Product {product_name} rated '{rating}' -> {product.status}")

        self.memory.save_product(product)

    def link_telegram_user(self, user_id: str, telegram_id: int, telegram_username: Optional[str] = None):
        """
        Link a Telegram user to a memory user profile.

        Args:
            user_id: Memory user ID ('household-member-a' or 'household-member-b')
            telegram_id: Telegram user ID
            telegram_username: Optional Telegram username
        """
        user = self.memory.get_user(user_id)

        if not user:
            # Create new user
            user = User(
                user_id=user_id,
                telegram_id=telegram_id,
                telegram_username=telegram_username
            )
        else:
            # Update existing user
            user.telegram_id = telegram_id
            user.telegram_username = telegram_username

        self.memory.save_user(user)
        logger.info(f"Linked Telegram user {telegram_id} (@{telegram_username}) to {user_id}")

    def get_user_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """
        Get user by Telegram ID.

        Args:
            telegram_id: Telegram user ID

        Returns:
            User object if found, None otherwise
        """
        all_users = self.memory.get_all_users()

        for user in all_users.values():
            if user.telegram_id == telegram_id:
                return user

        return None

    def set_product_preference(
        self,
        product_name: str,
        notes: Optional[str] = None,
        must_avoid: Optional[List[str]] = None,
        acceptable_substitutes: Optional[List[str]] = None
    ):
        """
        Set preferences for a product using the simplified schema.

        Args:
            product_name: Name of the product
            notes: Free-form notes about preferences (e.g., "Avoid nitrates, prefer organic")
            must_avoid: List of things to avoid - will be added to notes
            acceptable_substitutes: List of acceptable substitute products
        """
        product = self.memory.get_product(product_name)

        if not product:
            # Create new product with preferences
            product = Product(
                name=product_name,
                status='unknown'
            )

        # Build notes from must_avoid if provided
        if must_avoid:
            avoid_str = f"Avoid: {', '.join(must_avoid)}"
            if notes:
                product.notes = f"{avoid_str}. {notes}"
            else:
                product.notes = avoid_str
        elif notes:
            product.notes = notes

        if acceptable_substitutes:
            product.acceptable_substitutes = acceptable_substitutes

        self.memory.save_product(product)

        logger.info(f"Set preferences for {product_name}: notes={product.notes}")

    def update_product_brand(self, product_name: str, brand: str, actual_product_name: str):
        """
        Update product with actual brand and product name from purchase.

        Args:
            product_name: Generic product name (e.g., "ham")
            brand: Brand name
            actual_product_name: Full product name from store
        """
        product = self.memory.get_product(product_name)

        if not product:
            product = Product(name=product_name, status='trying')

        product.brand = brand

        self.memory.save_product(product)
        logger.info(f"Updated {product_name} with brand={brand}")

    def check_staples_due_for_reorder(self, buffer_days: int = 3) -> List[Dict[str, any]]:
        """
        Check which staples are due for reordering based on purchase history.

        Args:
            buffer_days: Number of days before reorder_after_weeks to start alerting

        Returns:
            List of staples due for reorder with:
                - name: Staple name
                - last_ordered: Days since last ordered
                - reorder_after_weeks: Expected reorder frequency
                - status: 'due' | 'soon' | 'ok'
                - message: Human-readable status message
        """
        staples = self.memory.get_staples()
        order_history = self.memory.get_order_history()
        due_staples = []

        for staple in staples:
            # Find last order containing this staple
            last_order_date = None
            for order in sorted(order_history, key=lambda o: o.date, reverse=True):
                for item in order.items:
                    # Match staple name to order item (case-insensitive, partial match)
                    if staple.name.lower() in item.product_name.lower():
                        last_order_date = order.date
                        break
                if last_order_date:
                    break

            # Calculate days since last ordered
            if last_order_date:
                days_since = (datetime.now() - last_order_date).days
            else:
                days_since = None  # Never ordered

            # Get reorder frequency
            reorder_after_weeks = staple.reorder_after_weeks or 2  # Default 2 weeks
            reorder_after_days = reorder_after_weeks * 7

            # Determine status
            if days_since is None:
                status = 'new'
                message = f"Haven't ordered {staple.name} yet"
            elif days_since >= reorder_after_days:
                status = 'due'
                weeks = days_since // 7
                message = f"It's been {weeks} week{'s' if weeks > 1 else ''} since you last ordered {staple.name}"
            elif days_since >= (reorder_after_days - buffer_days):
                status = 'soon'
                message = f"You might need {staple.name} soon (last ordered {days_since} days ago)"
            else:
                status = 'ok'
                message = f"{staple.name} is stocked (ordered {days_since} days ago)"

            due_staples.append({
                'name': staple.name,
                'staple': staple,
                'last_ordered_days': days_since,
                'reorder_after_weeks': reorder_after_weeks,
                'status': status,
                'message': message
            })

        # Sort by urgency: due > soon > new > ok
        status_priority = {'due': 0, 'soon': 1, 'new': 2, 'ok': 3}
        due_staples.sort(key=lambda x: (status_priority[x['status']], x['last_ordered_days'] or 0), reverse=True)

        return due_staples

    def get_staples_with_status(self) -> List[Dict[str, any]]:
        """
        Get all staples with their current reorder status.

        Returns:
            List of all staples with status info
        """
        return self.check_staples_due_for_reorder(buffer_days=3)

    def suggest_staples_to_add(self) -> List[str]:
        """
        Suggest staples that should be added to current shopping list.

        Returns:
            List of staple names that are due or soon to be reordered
        """
        staples = self.check_staples_due_for_reorder()
        suggestions = []

        for staple_info in staples:
            if staple_info['status'] in ['due', 'soon']:
                suggestions.append(staple_info['name'])

        return suggestions

    def detect_potential_staples(self, min_purchases: int = 3, weeks_lookback: int = 12) -> List[Dict[str, any]]:
        """
        Auto-detect items that could be staples based on purchase patterns.

        Args:
            min_purchases: Minimum number of purchases to consider
            weeks_lookback: How many weeks of history to analyze

        Returns:
            List of potential staples with:
                - product_name: Most common variant name
                - purchase_count: Number of times purchased
                - frequency_weeks: Estimated reorder frequency in weeks
                - confidence: 'high' | 'medium' | 'low'
                - first_purchase: Date of first purchase
                - last_purchase: Date of last purchase
                - is_already_staple: Boolean
        """
        from collections import defaultdict
        import statistics

        # Get order history
        order_history = self.memory.get_order_history()
        cutoff_date = datetime.now() - timedelta(weeks=weeks_lookback)
        recent_orders = [o for o in order_history if o.date >= cutoff_date]

        # Group by normalized product name
        product_purchases = defaultdict(list)

        for order in recent_orders:
            for item in order.items:
                # Normalize product name (remove brand-specific words for grouping)
                normalized = self._normalize_product_for_grouping(item.product_name)
                product_purchases[normalized].append({
                    'date': order.date,
                    'product_name': item.product_name,
                    'quantity': item.quantity
                })

        # Analyze each product
        potential_staples = []
        existing_staples = {s.name.lower() for s in self.memory.get_staples()}

        for normalized_name, purchases in product_purchases.items():
            purchase_count = len(purchases)

            # Skip if not purchased enough times
            if purchase_count < min_purchases:
                continue

            # Sort by date
            purchases.sort(key=lambda p: p['date'])

            # Calculate intervals between purchases
            intervals = []
            for i in range(1, len(purchases)):
                days_between = (purchases[i]['date'] - purchases[i-1]['date']).days
                intervals.append(days_between)

            # Calculate average frequency
            if intervals:
                avg_interval_days = statistics.mean(intervals)
                frequency_weeks = round(avg_interval_days / 7)

                # Confidence based on regularity
                if len(intervals) >= 4:
                    std_dev = statistics.stdev(intervals) if len(intervals) > 1 else 0
                    regularity = std_dev / avg_interval_days if avg_interval_days > 0 else 1

                    if regularity < 0.3:  # Very regular
                        confidence = 'high'
                    elif regularity < 0.5:  # Somewhat regular
                        confidence = 'medium'
                    else:
                        confidence = 'low'
                else:
                    confidence = 'low'
            else:
                frequency_weeks = 1
                confidence = 'low'

            # Use most common product name variant
            product_name_counts = defaultdict(int)
            for p in purchases:
                product_name_counts[p['product_name']] += 1
            most_common_name = max(product_name_counts.items(), key=lambda x: x[1])[0]

            # Check if already a staple
            is_already_staple = normalized_name.lower() in existing_staples or \
                                most_common_name.lower() in existing_staples

            potential_staples.append({
                'product_name': most_common_name,
                'normalized_name': normalized_name,
                'purchase_count': purchase_count,
                'frequency_weeks': max(1, frequency_weeks),  # At least weekly
                'confidence': confidence,
                'first_purchase': purchases[0]['date'],
                'last_purchase': purchases[-1]['date'],
                'is_already_staple': is_already_staple,
                'intervals': intervals
            })

        # Sort by confidence and purchase count
        confidence_priority = {'high': 0, 'medium': 1, 'low': 2}
        potential_staples.sort(
            key=lambda x: (confidence_priority[x['confidence']], -x['purchase_count'])
        )

        return potential_staples

    def _normalize_product_for_grouping(self, product_name: str) -> str:
        """
        Normalize product name for grouping similar items.

        Args:
            product_name: Full product name from store

        Returns:
            Normalized name for grouping
        """
        name = product_name.lower()

        # Remove common brand names (keep core product)
        brands_to_remove = [
            'oatly', 'alpro', 'minor figures', 'plenish',
            'yeo valley', 'fage', 'finnebrogue', 'gail',
            'natoora', 'meridian', 'lindt', 'boursin',
            'm&s', 'ocado', 'tesco', 'waitrose', 'organic',
            'free range', 'british', 'essential', 'finest'
        ]

        for brand in brands_to_remove:
            name = name.replace(brand, '').strip()

        # Remove common descriptors
        descriptors = [
            'barista', 'unsweetened', 'sweetened', 'semi-skimmed',
            'whole', 'skimmed', 'fresh', 'large', 'medium', 'small',
            'extra', 'premium', 'value', 'standard', 'pack of'
        ]

        for desc in descriptors:
            name = name.replace(desc, '').strip()

        # Remove numbers and measurements
        import re
        name = re.sub(r'\d+(\.\d+)?(ml|l|g|kg|pack|x)', '', name)

        # Clean up spaces
        name = ' '.join(name.split())

        return name.strip() or product_name.lower()

    def get_new_staple_suggestions(self) -> List[Dict[str, any]]:
        """
        Get staple suggestions that aren't already configured.

        Returns:
            List of potential staples that aren't already staples
        """
        all_potential = self.detect_potential_staples()
        return [s for s in all_potential if not s['is_already_staple']]
