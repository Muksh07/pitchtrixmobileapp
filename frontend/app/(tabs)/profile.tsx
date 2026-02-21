import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Image,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../contexts/AuthContext';
import { useRouter } from 'expo-router';

export default function Profile() {
  const { user, logout } = useAuth();
  const router = useRouter();

  const handleLogout = () => {
    Alert.alert(
      'Logout',
      'Are you sure you want to logout?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Logout',
          style: 'destructive',
          onPress: async () => {
            await logout();
            router.replace('/(auth)/login');
          },
        },
      ]
    );
  };

  if (!user) {
    return null;
  }

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Profile</Text>
        <TouchableOpacity onPress={handleLogout}>
          <Ionicons name="log-out-outline" size={24} color="#EF4444" />
        </TouchableOpacity>
      </View>

      <ScrollView>
        <View style={styles.profileHeader}>
          {user.picture ? (
            <Image source={{ uri: user.picture }} style={styles.profilePicture} />
          ) : (
            <View style={[styles.profilePicture, styles.profilePicturePlaceholder]}>
              <Ionicons name="person" size={48} color="#9CA3AF" />
            </View>
          )}
          <Text style={styles.name}>{user.name}</Text>
          <Text style={styles.email}>{user.email}</Text>

          {user.profile_type && (
            <View
              style={[
                styles.profileTypeBadge,
                user.profile_type === 'investor' ? styles.investorBadge : styles.startupBadge,
              ]}
            >
              <Ionicons
                name={user.profile_type === 'investor' ? 'briefcase' : 'rocket'}
                size={16}
                color={user.profile_type === 'investor' ? '#10B981' : '#3B82F6'}
              />
              <Text
                style={[
                  styles.profileTypeText,
                  user.profile_type === 'investor' ? styles.investorText : styles.startupText,
                ]}
              >
                {user.profile_type === 'investor' ? 'Investor' : 'Startup Enthusiast'}
              </Text>
            </View>
          )}
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>About</Text>
          <View style={styles.card}>
            {user.profile_type === 'startup' ? (
              <>
                {user.designation && (
                  <View style={styles.infoRow}>
                    <Ionicons name="briefcase-outline" size={20} color="#6B7280" />
                    <Text style={styles.infoText}>{user.designation}</Text>
                  </View>
                )}
                {user.startup_name && (
                  <View style={styles.infoRow}>
                    <Ionicons name="rocket-outline" size={20} color="#6B7280" />
                    <Text style={styles.infoText}>{user.startup_name}</Text>
                  </View>
                )}
                {user.industry && (
                  <View style={styles.infoRow}>
                    <Ionicons name="business-outline" size={20} color="#6B7280" />
                    <Text style={styles.infoText}>{user.industry}</Text>
                  </View>
                )}
                {user.funding_stage && (
                  <View style={styles.infoRow}>
                    <Ionicons name="trending-up-outline" size={20} color="#6B7280" />
                    <Text style={styles.infoText}>{user.funding_stage}</Text>
                  </View>
                )}
              </>
            ) : (
              <>
                {user.designation && (
                  <View style={styles.infoRow}>
                    <Ionicons name="briefcase-outline" size={20} color="#6B7280" />
                    <Text style={styles.infoText}>{user.designation}</Text>
                  </View>
                )}
                {user.firm_name && (
                  <View style={styles.infoRow}>
                    <Ionicons name="business-outline" size={20} color="#6B7280" />
                    <Text style={styles.infoText}>{user.firm_name}</Text>
                  </View>
                )}
                {user.investment_capacity_min && user.investment_capacity_max && (
                  <View style={styles.infoRow}>
                    <Ionicons name="cash-outline" size={20} color="#6B7280" />
                    <Text style={styles.infoText}>
                      ${user.investment_capacity_min.toLocaleString()} - ${user.investment_capacity_max.toLocaleString()}
                    </Text>
                  </View>
                )}
              </>
            )}

            {user.location && (
              <View style={styles.infoRow}>
                <Ionicons name="location-outline" size={20} color="#6B7280" />
                <Text style={styles.infoText}>{user.location}</Text>
              </View>
            )}

            {user.bio && (
              <View style={styles.bioContainer}>
                <Text style={styles.bioText}>{user.bio}</Text>
              </View>
            )}
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Actions</Text>
          <TouchableOpacity style={styles.actionButton}>
            <Ionicons name="pencil" size={20} color="#3B82F6" />
            <Text style={styles.actionButtonText}>Edit Profile</Text>
            <Ionicons name="chevron-forward" size={20} color="#9CA3AF" />
          </TouchableOpacity>

          <TouchableOpacity style={styles.actionButton}>
            <Ionicons name="people" size={20} color="#3B82F6" />
            <Text style={styles.actionButtonText}>My Connections</Text>
            <Ionicons name="chevron-forward" size={20} color="#9CA3AF" />
          </TouchableOpacity>

          <TouchableOpacity style={styles.actionButton}>
            <Ionicons name="notifications" size={20} color="#3B82F6" />
            <Text style={styles.actionButtonText}>Notifications</Text>
            <Ionicons name="chevron-forward" size={20} color="#9CA3AF" />
          </TouchableOpacity>

          <TouchableOpacity style={styles.actionButton}>
            <Ionicons name="settings" size={20} color="#3B82F6" />
            <Text style={styles.actionButtonText}>Settings</Text>
            <Ionicons name="chevron-forward" size={20} color="#9CA3AF" />
          </TouchableOpacity>
        </View>

        <TouchableOpacity style={styles.logoutButton} onPress={handleLogout}>
          <Ionicons name="log-out" size={20} color="#EF4444" />
          <Text style={styles.logoutButtonText}>Logout</Text>
        </TouchableOpacity>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#E5E7EB',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1F2937',
  },
  profileHeader: {
    alignItems: 'center',
    padding: 24,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#E5E7EB',
  },
  profilePicture: {
    width: 96,
    height: 96,
    borderRadius: 48,
    marginBottom: 16,
  },
  profilePicturePlaceholder: {
    backgroundColor: '#F3F4F6',
    justifyContent: 'center',
    alignItems: 'center',
  },
  name: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 4,
  },
  email: {
    fontSize: 14,
    color: '#6B7280',
    marginBottom: 12,
  },
  profileTypeBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
  },
  investorBadge: {
    backgroundColor: '#D1FAE5',
  },
  startupBadge: {
    backgroundColor: '#DBEAFE',
  },
  profileTypeText: {
    fontSize: 14,
    fontWeight: '600',
  },
  investorText: {
    color: '#10B981',
  },
  startupText: {
    color: '#3B82F6',
  },
  section: {
    marginTop: 16,
    paddingHorizontal: 16,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1F2937',
    marginBottom: 12,
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    gap: 12,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  infoText: {
    fontSize: 15,
    color: '#1F2937',
    flex: 1,
  },
  bioContainer: {
    marginTop: 4,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#F3F4F6',
  },
  bioText: {
    fontSize: 14,
    color: '#6B7280',
    lineHeight: 20,
  },
  actionButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#fff',
    padding: 16,
    borderRadius: 12,
    marginBottom: 8,
    gap: 12,
  },
  actionButtonText: {
    fontSize: 16,
    color: '#1F2937',
    flex: 1,
  },
  logoutButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    backgroundColor: '#fff',
    padding: 16,
    borderRadius: 12,
    margin: 16,
    borderWidth: 1,
    borderColor: '#FEE2E2',
  },
  logoutButtonText: {
    fontSize: 16,
    color: '#EF4444',
    fontWeight: '600',
  },
});
