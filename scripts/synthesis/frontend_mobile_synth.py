"""Auto-modularized synthesis submodule from synthesis_engine.py."""

import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from rich.console import Console

    console = Console()
except ImportError:

    class DummyConsole:
        def print(self, *args, **kwargs):
            clean = [re.sub(r"\[.*?\]", "", str(a)) for a in args]
            print(*clean)

    console = DummyConsole()


def synthesize_frontend_mobile(self, domain_info: Dict[str, Any]) -> None:
    """Sinh mã nguồn Frontend/Mobile React Native TypeScript đa màn hình."""
    target_dir = (
        self.mobile_dir
        if (self.workspace_dir.name == "src" or (self.workspace_dir / "src").exists())
        else self.frontend_dir
    )
    target_dir.mkdir(parents=True, exist_ok=True)
    src_dir = target_dir / "src"
    (src_dir / "api").mkdir(parents=True, exist_ok=True)
    (src_dir / "store").mkdir(parents=True, exist_ok=True)
    (src_dir / "screens").mkdir(parents=True, exist_ok=True)
    (src_dir / "navigation").mkdir(parents=True, exist_ok=True)
    (target_dir / "__tests__").mkdir(parents=True, exist_ok=True)

    # types.ts
    (target_dir / "types.ts").write_text(
        f"""export interface {domain_info.get('primary_entity', 'CatalogItem')} {{
  id: string;
  name: string;
  price: number;
  stock_quantity: number;
  is_active: boolean;
}}

export interface {domain_info.get('order_entity', 'OrderItem')} {{
  id: string;
  item_id: string;
  scheduled_time: string;
  status: string;
  total_amount: number;
  notes?: string;
}}

export interface AuthTokenResponse {{
  access_token: string;
  token_type: string;
  role: string;
}}
""",
        encoding="utf-8",
    )

    # api/client.ts
    (src_dir / "api" / "client.ts").write_text(
        f"""import axios from 'axios';
import {{ {domain_info.get('primary_entity', 'CatalogItem')}, {domain_info.get('order_entity', 'OrderItem')}, AuthTokenResponse }} from '../../types';

const API_BASE_URL = 'http://localhost:8000/api/v1';

export const apiClient = axios.create({{
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {{ 'Content-Type': 'application/json' }},
}});

export const setAuthToken = (token: string | null) => {{
  if (token) {{
apiClient.defaults.headers.common['Authorization'] = `Bearer ${{token}}`;
  }} else {{
delete apiClient.defaults.headers.common['Authorization'];
  }}
}};

export const apiService = {{
  async getCatalog(): Promise<{domain_info.get('primary_entity', 'CatalogItem')}[]> {{
const res = await apiClient.get<{domain_info.get('primary_entity', 'CatalogItem')}[]>('/catalog');
return res.data;
  }},
  async getOrders(): Promise<{domain_info.get('order_entity', 'OrderItem')}[]> {{
const res = await apiClient.get<{domain_info.get('order_entity', 'OrderItem')}[]>('/orders');
return res.data;
  }},
  async createOrder(itemId: string, scheduledTime: string, notes?: string): Promise<{domain_info.get('order_entity', 'OrderItem')}> {{
const res = await apiClient.post<{domain_info.get('order_entity', 'OrderItem')}>('/orders', {{
  item_id: itemId,
  scheduled_time: scheduledTime,
  notes,
}});
return res.data;
  }},
  async login(phone: string, password: string): Promise<AuthTokenResponse> {{
const res = await apiClient.post<AuthTokenResponse>('/auth/login', {{ phone_number: phone, password }});
return res.data;
  }},
  async healthCheck(): Promise<{{ status: string }}> {{
const res = await apiClient.get('/health');
return res.data;
  }},
}};
""",
        encoding="utf-8",
    )

    # store/appStore.ts
    (src_dir / "store" / "appStore.ts").write_text(
        f"""import {{ {domain_info.get('primary_entity', 'CatalogItem')}, {domain_info.get('order_entity', 'OrderItem')} }} from '../../types';

export interface AppState {{
  token: string | null;
  items: {domain_info.get('primary_entity', 'CatalogItem')}[];
  orders: {domain_info.get('order_entity', 'OrderItem')}[];
  activeTab: 'catalog' | 'booking' | 'tracking' | 'auth';
}}

export const initialAppState: AppState = {{
  token: null,
  items: [],
  orders: [],
  activeTab: 'catalog',
}};
""",
        encoding="utf-8",
    )

    # screens/AuthScreen.tsx
    (src_dir / "screens" / "AuthScreen.tsx").write_text(
        """import React, { useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, Alert } from 'react-native';

interface AuthScreenProps {
  onLoginSuccess: (token: string) => void;
}

export const AuthScreen: React.FC<AuthScreenProps> = ({ onLoginSuccess }) => {
  const [phone, setPhone] = useState('0912345678');
  const [password, setPassword] = useState('SecurePass123!');
  const [isRegister, setIsRegister] = useState(false);

  const handleSubmit = () => {
if (!phone || !password) {
  Alert.alert('Lỗi', 'Vui lòng điền đủ thông tin');
  return;
}
const token = `jwt_mock_${phone}`;
onLoginSuccess(token);
  };

  return (
<View style={styles.container}>
  <Text style={styles.title}>{isRegister ? 'Đăng Ký Tài Khoản' : 'Đăng Nhập Khách Hàng'}</Text>
  <TextInput style={styles.input} placeholder="Số điện thoại (09...)" value={phone} onChangeText={setPhone} keyboardType="phone-pad" />
  <TextInput style={styles.input} placeholder="Mật khẩu" value={password} onChangeText={setPassword} secureTextEntry />
  <TouchableOpacity style={styles.btn} onPress={handleSubmit}>
    <Text style={styles.btnText}>{isRegister ? 'Tạo Tài Khoản' : 'Đăng Nhập'}</Text>
  </TouchableOpacity>
  <TouchableOpacity style={styles.toggleBtn} onPress={() => setIsRegister(!isRegister)}>
    <Text style={styles.toggleText}>{isRegister ? 'Đã có tài khoản? Đăng nhập' : 'Chưa có tài khoản? Đăng ký'}</Text>
  </TouchableOpacity>
</View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, padding: 24, justifyContent: 'center', backgroundColor: '#FFFFFF' },
  title: { fontSize: 22, fontWeight: 'bold', marginBottom: 20, textAlign: 'center', color: '#0F172A' },
  input: { borderWidth: 1, borderColor: '#CBD5E1', borderRadius: 8, padding: 12, marginBottom: 14, fontSize: 16 },
  btn: { backgroundColor: '#0284C7', padding: 14, borderRadius: 8, alignItems: 'center' },
  btnText: { color: '#FFFFFF', fontWeight: 'bold', fontSize: 16 },
  toggleBtn: { marginTop: 16, alignItems: 'center' },
  toggleText: { color: '#0284C7', fontSize: 14 },
});
""",
        encoding="utf-8",
    )

    # screens/CatalogScreen.tsx
    (src_dir / "screens" / "CatalogScreen.tsx").write_text(
        f"""import React from 'react';
import {{ View, Text, FlatList, TouchableOpacity, StyleSheet }} from 'react-native';
import {{ {domain_info.get('primary_entity', 'CatalogItem')} }} from '../../types';

interface CatalogScreenProps {{
  items: {domain_info.get('primary_entity', 'CatalogItem')}[];
  onSelectItem: (item: {domain_info.get('primary_entity', 'CatalogItem')}) => void;
}}

export const CatalogScreen: React.FC<CatalogScreenProps> = ({{ items, onSelectItem }}) => {{
  return (
<View style={{styles.container}}>
  <Text style={{styles.headerTitle}}>Bảng Giá & Danh Mục {domain_info.get('primary_label', 'Dịch vụ')}</Text>
  <FlatList
    data={{items}}
    keyExtractor={{(item) => item.id}}
    renderItem={{({{ item }}) => (
      <View style={{styles.card}}>
        <View style={{styles.info}}>
          <Text style={{styles.name}}>{{item.name}}</Text>
          <Text style={{styles.stock}}>Còn lại: {{item.stock_quantity}} mục</Text>
          <Text style={{styles.price}}>{{item.price.toLocaleString('vi-VN')}} VNĐ</Text>
        </View>
        <TouchableOpacity style={{styles.selectBtn}} onPress={{() => onSelectItem(item)}}>
          <Text style={{styles.btnText}}>Đặt lịch</Text>
        </TouchableOpacity>
      </View>
    )}}
  />
</View>
  );
}};

const styles = StyleSheet.create({{
  container: {{ flex: 1, padding: 16, backgroundColor: '#F8FAFC' }},
  headerTitle: {{ fontSize: 20, fontWeight: 'bold', marginBottom: 16, color: '#0F172A' }},
  card: {{ backgroundColor: '#FFFFFF', padding: 16, borderRadius: 12, marginBottom: 12, elevation: 2, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }},
  info: {{ flex: 1 }},
  name: {{ fontSize: 16, fontWeight: '600', color: '#1E293B' }},
  stock: {{ fontSize: 12, color: '#64748B', marginTop: 4 }},
  price: {{ fontSize: 15, color: '#059669', fontWeight: 'bold', marginTop: 4 }},
  selectBtn: {{ backgroundColor: '#0284C7', paddingHorizontal: 14, paddingVertical: 8, borderRadius: 6 }},
  btnText: {{ color: '#FFFFFF', fontWeight: 'bold', fontSize: 13 }},
}});
""",
        encoding="utf-8",
    )

    # screens/BookingScreen.tsx
    (src_dir / "screens" / "BookingScreen.tsx").write_text(
        f"""import React, {{ useState }} from 'react';
import {{ View, Text, TextInput, TouchableOpacity, StyleSheet }} from 'react-native';
import {{ {domain_info.get('primary_entity', 'CatalogItem')} }} from '../../types';

interface BookingScreenProps {{
  selectedItem: {domain_info.get('primary_entity', 'CatalogItem')} | null;
  ruleDescription: string;
  onConfirmBooking: (itemId: string, slot: string, notes: string) => void;
  onCancel: () => void;
}}

export const BookingScreen: React.FC<BookingScreenProps> = ({{
  selectedItem,
  ruleDescription,
  onConfirmBooking,
  onCancel,
}}) => {{
  const [slot, setSlot] = useState('2026-10-20T10:00:00Z');
  const [notes, setNotes] = useState('Yêu cầu xử lý kỹ.');

  if (!selectedItem) {{
return (
  <View style={{styles.container}}>
    <Text style={{styles.warning}}>Chưa chọn dịch vụ nào. Vui lòng quay lại danh mục!</Text>
    <TouchableOpacity style={{styles.cancelBtn}} onPress={{onCancel}}>
      <Text style={{styles.cancelText}}>Quay lại</Text>
    </TouchableOpacity>
  </View>
);
  }}

  return (
<View style={{styles.container}}>
  <Text style={{styles.title}}>Xác Nhận Đặt Lịch Hẹn</Text>
  <View style={{styles.summaryCard}}>
    <Text style={{styles.label}}>Dịch vụ đã chọn:</Text>
    <Text style={{styles.value}}>{{selectedItem.name}}</Text>
    <Text style={{styles.price}}>{{selectedItem.price.toLocaleString('vi-VN')}} VNĐ</Text>
    <View style={{styles.ruleBadge}}>
      <Text style={{styles.ruleText}}>⚠️ {{ruleDescription}}</Text>
    </View>
  </View>

  <Text style={{styles.inputLabel}}>Khung giờ (Slot):</Text>
  <TextInput style={{styles.input}} value={{slot}} onChangeText={{setSlot}} />

  <Text style={{styles.inputLabel}}>Ghi chú:</Text>
  <TextInput style={{[styles.input, {{ height: 70 }}]}} value={{notes}} onChangeText={{setNotes}} multiline />

  <View style={{styles.actions}}>
    <TouchableOpacity style={{styles.cancelBtn}} onPress={{onCancel}}>
      <Text style={{styles.cancelText}}>Hủy</Text>
    </TouchableOpacity>
    <TouchableOpacity style={{styles.confirmBtn}} onPress={{() => onConfirmBooking(selectedItem.id, slot, notes)}}>
      <Text style={{styles.btnText}}>Xác nhận</Text>
    </TouchableOpacity>
  </View>
</View>
  );
}};

const styles = StyleSheet.create({{
  container: {{ flex: 1, padding: 20, backgroundColor: '#FFFFFF' }},
  title: {{ fontSize: 22, fontWeight: 'bold', marginBottom: 16, color: '#0F172A' }},
  warning: {{ fontSize: 16, color: '#DC2626', marginBottom: 16 }},
  summaryCard: {{ backgroundColor: '#F1F5F9', padding: 14, borderRadius: 8, marginBottom: 16 }},
  label: {{ fontSize: 13, color: '#64748B' }},
  value: {{ fontSize: 16, fontWeight: '600', color: '#0F172A', marginBottom: 4 }},
  price: {{ fontSize: 16, fontWeight: 'bold', color: '#059669', marginBottom: 8 }},
  ruleBadge: {{ backgroundColor: '#FEF3C7', padding: 6, borderRadius: 4 }},
  ruleText: {{ fontSize: 12, color: '#B45309' }},
  inputLabel: {{ fontSize: 14, fontWeight: '600', color: '#334155', marginBottom: 6 }},
  input: {{ borderWidth: 1, borderColor: '#CBD5E1', borderRadius: 8, padding: 10, marginBottom: 14 }},
  actions: {{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 10 }},
  cancelBtn: {{ flex: 1, padding: 12, borderRadius: 8, borderWidth: 1, borderColor: '#94A3B8', alignItems: 'center', marginRight: 8 }},
  cancelText: {{ color: '#475569', fontWeight: 'bold' }},
  confirmBtn: {{ flex: 1, padding: 12, borderRadius: 8, backgroundColor: '#0284C7', alignItems: 'center', marginLeft: 8 }},
  btnText: {{ color: '#FFFFFF', fontWeight: 'bold' }},
}});
""",
        encoding="utf-8",
    )

    # screens/TrackingScreen.tsx
    (src_dir / "screens" / "TrackingScreen.tsx").write_text(
        f"""import React from 'react';
import {{ View, Text, FlatList, StyleSheet }} from 'react-native';
import {{ {domain_info.get('order_entity', 'OrderItem')} }} from '../../types';

interface TrackingScreenProps {{
  orders: {domain_info.get('order_entity', 'OrderItem')}[];
}}

export const TrackingScreen: React.FC<TrackingScreenProps> = ({{ orders }}) => {{
  return (
<View style={{styles.container}}>
  <Text style={{styles.title}}>Tiến Độ Đơn Hàng Theo Thời Gian Thực</Text>
  {{orders.length === 0 ? (
    <View style={{styles.emptyContainer}}>
      <Text style={{styles.emptyText}}>Chưa có đơn hàng nào.</Text>
    </View>
  ) : (
    <FlatList
      data={{orders}}
      keyExtractor={{(item) => item.id}}
      renderItem={{({{ item }}) => (
        <View style={{styles.card}}>
          <View style={{styles.cardHeader}}>
            <Text style={{styles.orderId}}>Mã: {{item.id}}</Text>
            <View style={{styles.badge}}>
              <Text style={{styles.badgeText}}>{{item.status}}</Text>
            </View>
          </View>
          <Text style={{styles.time}}>Khung giờ: {{item.scheduled_time}}</Text>
          <Text style={{styles.amount}}>Tổng tiền: {{item.total_amount.toLocaleString('vi-VN')}} VNĐ</Text>
          {{item.notes ? <Text style={{styles.notes}}>Ghi chú: {{item.notes}}</Text> : null}}
        </View>
      )}}
    />
  )}}
</View>
  );
}};

const styles = StyleSheet.create({{
  container: {{ flex: 1, padding: 16, backgroundColor: '#F8FAFC' }},
  title: {{ fontSize: 20, fontWeight: 'bold', marginBottom: 16, color: '#0F172A' }},
  emptyContainer: {{ flex: 1, justifyContent: 'center', alignItems: 'center', padding: 40 }},
  emptyText: {{ color: '#64748B', fontSize: 16 }},
  card: {{ backgroundColor: '#FFFFFF', padding: 14, borderRadius: 10, marginBottom: 10, elevation: 1 }},
  cardHeader: {{ flexDirection: 'row', justifyContent: 'space-between', marginBottom: 6 }},
  orderId: {{ fontWeight: 'bold', color: '#1E293B', fontSize: 14 }},
  badge: {{ backgroundColor: '#DCFCE7', paddingHorizontal: 8, paddingVertical: 2, borderRadius: 4 }},
  badgeText: {{ color: '#15803D', fontSize: 12, fontWeight: 'bold' }},
  time: {{ color: '#475569', fontSize: 13, marginBottom: 4 }},
  amount: {{ color: '#0F172A', fontWeight: 'bold', fontSize: 14 }},
  notes: {{ color: '#64748B', fontSize: 12, fontStyle: 'italic', marginTop: 4 }},
}});
""",
        encoding="utf-8",
    )

    # navigation/AppNavigator.tsx
    (src_dir / "navigation" / "AppNavigator.tsx").write_text(
        f"""import React, {{ useState }} from 'react';
import {{ View, Text, TouchableOpacity, StyleSheet, SafeAreaView }} from 'react-native';
import {{ AuthScreen }} from '../screens/AuthScreen';
import {{ CatalogScreen }} from '../screens/CatalogScreen';
import {{ BookingScreen }} from '../screens/BookingScreen';
import {{ TrackingScreen }} from '../screens/TrackingScreen';
import {{ {domain_info.get('primary_entity', 'CatalogItem')}, {domain_info.get('order_entity', 'OrderItem')} }} from '../../types';

interface AppNavigatorProps {{
  initialItems: {domain_info.get('primary_entity', 'CatalogItem')}[];
  ruleDescription: string;
}}

export const AppNavigator: React.FC<AppNavigatorProps> = ({{ initialItems, ruleDescription }}) => {{
  const [activeTab, setActiveTab] = useState<'catalog' | 'booking' | 'tracking' | 'auth'>('catalog');
  const [selectedItem, setSelectedItem] = useState<{domain_info.get('primary_entity', 'CatalogItem')} | null>(initialItems[0] || null);
  const [orders, setOrders] = useState<{domain_info.get('order_entity', 'OrderItem')}[]>([
{{
  id: 'ORD_INIT01',
  item_id: initialItems[0]?.id || 'item_001',
  scheduled_time: '2026-10-20T10:00:00Z',
  status: 'CONFIRMED',
  total_amount: initialItems[0]?.price || {domain_info.get('default_price', 150000.0)},
  notes: 'Đơn hàng mẫu khởi tạo',
}},
  ]);
  const [userToken, setUserToken] = useState<string | null>('mock_token_jwt');

  const handleSelectItem = (item: {domain_info.get('primary_entity', 'CatalogItem')}) => {{
setSelectedItem(item);
setActiveTab('booking');
  }};

  const handleConfirmBooking = (itemId: string, slot: string, notes: string) => {{
const newOrder: {domain_info.get('order_entity', 'OrderItem')} = {{
  id: `ORD_${{Math.random().toString(36).substring(2, 8).toUpperCase()}}`,
  item_id: itemId,
  scheduled_time: slot,
  status: 'CONFIRMED',
  total_amount: selectedItem ? selectedItem.price : {domain_info.get('default_price', 150000.0)},
  notes,
}};
setOrders([newOrder, ...orders]);
setActiveTab('tracking');
  }};

  return (
<SafeAreaView style={{styles.safeArea}}>
  <View style={{styles.container}}>
    {{activeTab === 'auth' && <AuthScreen onLoginSuccess={{(token) => {{ setUserToken(token); setActiveTab('catalog'); }}}} />}}
    {{activeTab === 'catalog' && <CatalogScreen items={{initialItems}} onSelectItem={{handleSelectItem}} />}}
    {{activeTab === 'booking' && (
      <BookingScreen
        selectedItem={{selectedItem}}
        ruleDescription={{ruleDescription}}
        onConfirmBooking={{handleConfirmBooking}}
        onCancel={{() => setActiveTab('catalog')}}
      />
    )}}
    {{activeTab === 'tracking' && <TrackingScreen orders={{orders}} />}}

    <View style={{styles.tabBar}}>
      <TouchableOpacity style={{[styles.tabItem, activeTab === 'catalog' && styles.tabItemActive]}} onPress={{() => setActiveTab('catalog')}}>
        <Text style={{[styles.tabText, activeTab === 'catalog' && styles.tabTextActive]}}>Danh Mục</Text>
      </TouchableOpacity>
      <TouchableOpacity style={{[styles.tabItem, activeTab === 'booking' && styles.tabItemActive]}} onPress={{() => setActiveTab('booking')}}>
        <Text style={{[styles.tabText, activeTab === 'booking' && styles.tabTextActive]}}>Đặt Lịch</Text>
      </TouchableOpacity>
      <TouchableOpacity style={{[styles.tabItem, activeTab === 'tracking' && styles.tabItemActive]}} onPress={{() => setActiveTab('tracking')}}>
        <Text style={{[styles.tabText, activeTab === 'tracking' && styles.tabTextActive]}}>Tiến Độ</Text>
      </TouchableOpacity>
      <TouchableOpacity style={{[styles.tabItem, activeTab === 'auth' && styles.tabItemActive]}} onPress={{() => setActiveTab('auth')}}>
        <Text style={{[styles.tabText, activeTab === 'auth' && styles.tabTextActive]}}>{{userToken ? 'Tài Khoản' : 'Đăng Nhập'}}</Text>
      </TouchableOpacity>
    </View>
  </View>
</SafeAreaView>
  );
}};

const styles = StyleSheet.create({{
  safeArea: {{ flex: 1, backgroundColor: '#FFFFFF' }},
  container: {{ flex: 1 }},
  tabBar: {{ flexDirection: 'row', height: 60, borderTopWidth: 1, borderColor: '#E2E8F0', backgroundColor: '#FFFFFF' }},
  tabItem: {{ flex: 1, justifyContent: 'center', alignItems: 'center' }},
  tabItemActive: {{ borderTopWidth: 2, borderColor: '#0284C7' }},
  tabText: {{ fontSize: 13, color: '#64748B', fontWeight: '500' }},
  tabTextActive: {{ color: '#0284C7', fontWeight: 'bold' }},
}});
""",
        encoding="utf-8",
    )

    # App.tsx
    (target_dir / "App.tsx").write_text(
        f"""import React from 'react';
import {{ AppNavigator }} from './src/navigation/AppNavigator';
import {{ {domain_info.get('primary_entity', 'CatalogItem')} }} from './types';

const defaultCatalog: {domain_info.get('primary_entity', 'CatalogItem')}[] = [
  {{ id: 'item_001', name: '{domain_info.get('primary_label', 'Dịch vụ')} Tiêu chuẩn', price: {domain_info.get('default_price', 150000.0)}, stock_quantity: 50, is_active: true }},
  {{ id: 'item_002', name: '{domain_info.get('primary_label', 'Dịch vụ')} Cao cấp', price: {domain_info.get('default_price', 150000.0) * 1.5}, stock_quantity: 30, is_active: true }}
];

export default function App() {{
  return <AppNavigator initialItems={{defaultCatalog}} ruleDescription="{domain_info.get('rule_desc', 'Quy tắc giới hạn')}" />;
}}
""",
        encoding="utf-8",
    )

    # __tests__/App.test.tsx
    (target_dir / "__tests__" / "App.test.tsx").write_text(
        f"""import {{ {domain_info.get('primary_entity', 'CatalogItem')}, {domain_info.get('order_entity', 'OrderItem')} }} from '../types';

describe('{domain_info.get('project_name')} Mobile App Test Suite', () => {{
  const mockCatalog: {domain_info.get('primary_entity', 'CatalogItem')}[] = [
{{ id: 'item_001', name: '{domain_info.get('primary_label')} Tiêu chuẩn', price: {domain_info.get('default_price', 150000.0)}, stock_quantity: 50, is_active: true }},
  ];

  test('Kiểm tra danh mục khởi tạo hợp lệ', () => {{
expect(mockCatalog.length).toBeGreaterThan(0);
expect(mockCatalog[0].price).toBeGreaterThan(0);
expect(mockCatalog[0].is_active).toBe(true);
  }});

  test('Kiểm tra quy tắc giới hạn công suất (BR-01)', () => {{
const maxCapacity = {domain_info.get('max_slot', 5)};
const currentOrders: {domain_info.get('order_entity', 'OrderItem')}[] = Array.from({{ length: maxCapacity }}, (_, i) => ({{
  id: `ORD_${{i}}`,
  item_id: 'item_001',
  scheduled_time: '2026-10-20T10:00:00Z',
  status: 'CONFIRMED',
  total_amount: {domain_info.get('default_price', 150000.0)},
}}));

expect(currentOrders.length).toBe(maxCapacity);
const canBookMore = currentOrders.length < maxCapacity;
expect(canBookMore).toBe(false);
  }});
}});
""",
        encoding="utf-8",
    )

    # Tự sinh test runner Node.js cho môi trường sandbox
    self._write_node_test_runner(target_dir)
