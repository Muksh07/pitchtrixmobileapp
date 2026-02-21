import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, TextInput, ScrollView, Alert } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../contexts/AuthContext';
import { KeyboardAwareScrollView } from 'react-native-keyboard-aware-scroll-view';

export default function ProfileSetup() {
  const { updateUser, user } = useAuth();
  const router = useRouter();
  const [profileType, setProfileType] = useState<'startup' | 'investor' | null>(null);
  const [formData, setFormData] = useState({
    designation: '',
    startup_name: '',
    industry: '',
    bio: '',
    location: '',
    funding_required: '',
    funding_stage: '',
    firm_name: '',
    investment_capacity_min: '',
    investment_capacity_max: '',
    geographic_preference: '',
  });

  const handleSubmit = async () => {
    if (!profileType) {
      Alert.alert('Error', 'Please select a profile type');
      return;
    }

    try {
      const submitData: any = {
        profile_type: profileType,
        bio: formData.bio,
        location: formData.location,
      };

      if (profileType === 'startup') {
        submitData.designation = formData.designation;
        submitData.startup_name = formData.startup_name;
        submitData.industry = formData.industry;
        submitData.funding_required = formData.funding_required ? parseFloat(formData.funding_required) : undefined;
        submitData.funding_stage = formData.funding_stage;
      } else {
        submitData.firm_name = formData.firm_name;
        submitData.designation = formData.designation;
        submitData.industry_focus = formData.industry ? [formData.industry] : [];
        submitData.investment_capacity_min = formData.investment_capacity_min ? parseFloat(formData.investment_capacity_min) : undefined;
        submitData.investment_capacity_max = formData.investment_capacity_max ? parseFloat(formData.investment_capacity_max) : undefined;
        submitData.geographic_preference = formData.geographic_preference;
      }

      await updateUser(submitData);
      router.replace('/(tabs)/feed');
    } catch (error) {
      Alert.alert('Error', 'Failed to setup profile. Please try again.');
    }
  };

  if (!profileType) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.content}>
          <Text style={styles.title}>I am a...</Text>
          <Text style={styles.subtitle}>Choose your profile type</Text>

          <View style={styles.typeContainer}>
            <TouchableOpacity
              style={styles.typeCard}
              onPress={() => setProfileType('startup')}
            >
              <Ionicons name="rocket" size={48} color="#3B82F6" />
              <Text style={styles.typeTitle}>Startup Enthusiast</Text>
              <Text style={styles.typeDescription}>
                Share your ideas, find investors, and connect with other founders
              </Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={styles.typeCard}
              onPress={() => setProfileType('investor')}
            >
              <Ionicons name="briefcase" size={48} color="#10B981" />
              <Text style={styles.typeTitle}>Investor</Text>
              <Text style={styles.typeDescription}>
                Discover startups, evaluate pitches, and find investment opportunities
              </Text>
            </TouchableOpacity>
          </View>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <KeyboardAwareScrollView style={styles.formContainer}>
        <View style={styles.header}>
          <TouchableOpacity onPress={() => setProfileType(null)}>
            <Ionicons name="arrow-back" size={24} color="#1F2937" />
          </TouchableOpacity>
          <Text style={styles.formTitle}>
            {profileType === 'startup' ? 'Startup Profile' : 'Investor Profile'}
          </Text>
          <View style={{ width: 24 }} />
        </View>

        <View style={styles.form}>
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Designation/Title *</Text>
            <TextInput
              style={styles.input}
              value={formData.designation}
              onChangeText={(text) => setFormData({ ...formData, designation: text })}
              placeholder="e.g., Founder, CEO, Angel Investor"
            />
          </View>

          {profileType === 'startup' ? (
            <>
              <View style={styles.inputGroup}>
                <Text style={styles.label}>Startup Name *</Text>
                <TextInput
                  style={styles.input}
                  value={formData.startup_name}
                  onChangeText={(text) => setFormData({ ...formData, startup_name: text })}
                  placeholder="Your startup name"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.label}>Industry *</Text>
                <TextInput
                  style={styles.input}
                  value={formData.industry}
                  onChangeText={(text) => setFormData({ ...formData, industry: text })}
                  placeholder="e.g., Fintech, HealthTech, EdTech"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.label}>Funding Required ($)</Text>
                <TextInput
                  style={styles.input}
                  value={formData.funding_required}
                  onChangeText={(text) => setFormData({ ...formData, funding_required: text })}
                  placeholder="e.g., 500000"
                  keyboardType="numeric"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.label}>Funding Stage</Text>
                <TextInput
                  style={styles.input}
                  value={formData.funding_stage}
                  onChangeText={(text) => setFormData({ ...formData, funding_stage: text })}
                  placeholder="e.g., Seed, Series A, Series B"
                />
              </View>
            </>
          ) : (
            <>
              <View style={styles.inputGroup}>
                <Text style={styles.label}>Firm Name</Text>
                <TextInput
                  style={styles.input}
                  value={formData.firm_name}
                  onChangeText={(text) => setFormData({ ...formData, firm_name: text })}
                  placeholder="Your firm name (if applicable)"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.label}>Industry Focus</Text>
                <TextInput
                  style={styles.input}
                  value={formData.industry}
                  onChangeText={(text) => setFormData({ ...formData, industry: text })}
                  placeholder="e.g., Fintech, HealthTech"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.label}>Min Investment Capacity ($)</Text>
                <TextInput
                  style={styles.input}
                  value={formData.investment_capacity_min}
                  onChangeText={(text) => setFormData({ ...formData, investment_capacity_min: text })}
                  placeholder="e.g., 50000"
                  keyboardType="numeric"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.label}>Max Investment Capacity ($)</Text>
                <TextInput
                  style={styles.input}
                  value={formData.investment_capacity_max}
                  onChangeText={(text) => setFormData({ ...formData, investment_capacity_max: text })}
                  placeholder="e.g., 1000000"
                  keyboardType="numeric"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.label}>Geographic Preference</Text>
                <TextInput
                  style={styles.input}
                  value={formData.geographic_preference}
                  onChangeText={(text) => setFormData({ ...formData, geographic_preference: text })}
                  placeholder="e.g., North America, Europe, Global"
                />
              </View>
            </>
          )}

          <View style={styles.inputGroup}>
            <Text style={styles.label}>Bio</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              value={formData.bio}
              onChangeText={(text) => setFormData({ ...formData, bio: text })}
              placeholder="Tell us about yourself"
              multiline
              numberOfLines={4}
            />
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.label}>Location</Text>
            <TextInput
              style={styles.input}
              value={formData.location}
              onChangeText={(text) => setFormData({ ...formData, location: text })}
              placeholder="e.g., San Francisco, CA"
            />
          </View>

          <TouchableOpacity style={styles.submitButton} onPress={handleSubmit}>
            <Text style={styles.submitButtonText}>Complete Profile</Text>
          </TouchableOpacity>
        </View>
      </KeyboardAwareScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
  },
  content: {
    flex: 1,
    padding: 24,
  },
  title: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 16,
    color: '#6B7280',
    marginBottom: 32,
  },
  typeContainer: {
    gap: 16,
  },
  typeCard: {
    borderWidth: 2,
    borderColor: '#E5E7EB',
    borderRadius: 16,
    padding: 24,
    alignItems: 'center',
  },
  typeTitle: {
    fontSize: 20,
    fontWeight: '600',
    color: '#1F2937',
    marginTop: 16,
    marginBottom: 8,
  },
  typeDescription: {
    fontSize: 14,
    color: '#6B7280',
    textAlign: 'center',
  },
  formContainer: {
    flex: 1,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#E5E7EB',
  },
  formTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1F2937',
  },
  form: {
    padding: 24,
    gap: 20,
  },
  inputGroup: {
    gap: 8,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1F2937',
  },
  input: {
    borderWidth: 1,
    borderColor: '#D1D5DB',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    color: '#1F2937',
  },
  textArea: {
    height: 100,
    textAlignVertical: 'top',
  },
  submitButton: {
    backgroundColor: '#3B82F6',
    padding: 16,
    borderRadius: 8,
    alignItems: 'center',
    marginTop: 8,
  },
  submitButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
});