<template>
  <nav class="bg-blue-600 text-white shadow-lg">
    <div class="container mx-auto px-4">
      <div class="flex justify-between items-center h-16">
        <!-- Logo et titre -->
        <div class="flex items-center space-x-4">
          <router-link to="/" class="text-xl font-bold hover:text-blue-200">
            🎾 Corpo Padel
          </router-link>
        </div>

        <!-- Menu principal -->
        <div class="hidden md:flex space-x-4">
          <router-link to="/" class="px-3 py-2 rounded hover:bg-blue-700">
            Accueil
          </router-link>
          <router-link to="/planning" class="px-3 py-2 rounded hover:bg-blue-700">
            Planning
          </router-link>
          <router-link to="/matches" class="px-3 py-2 rounded hover:bg-blue-700">
            Matchs
          </router-link>
          <router-link to="/results" class="px-3 py-2 rounded hover:bg-blue-700">
            Résultats
          </router-link>
          <router-link to="/teams" class="px-3 py-2 rounded hover:bg-blue-700">
            Équipes
          </router-link>
          <router-link 
            v-if="authStore.isAdmin" 
            to="/admin" 
            class="px-3 py-2 rounded hover:bg-blue-700"
          >
            Administration
          </router-link>
          <router-link 
              v-if="authStore.user?.role === 'ADMINISTRATEUR'"
              to="/players" 
              class="text-white hover:bg-blue-700 px-3 py-2 rounded-md"
            >
              Joueurs
        </router-link>
        <router-link to="/pools" class="px-3 py-2 rounded hover:bg-blue-700">
            Pools
          </router-link>
        </div>

        <!-- Menu utilisateur -->
        <div class="flex items-center space-x-4">
          <router-link to="/profile" class="flex items-center px-3 py-2 rounded hover:bg-blue-700">
            <img
              v-if="profilePhoto"
              :src="getPhotoUrl(profilePhoto)"
              alt="Photo de profil"
              class="w-8 h-8 rounded-full object-cover mr-2"
            />
            <span v-else class="mr-2">👤</span>
            {{ 'Profil' }}
          </router-link>
          <button 
            @click="handleLogout" 
            class="px-4 py-2 bg-red-500 rounded hover:bg-red-600"
          >
            Déconnexion
          </button>
        </div>
      </div>
    </div>
  </nav>
</template>

<script setup>
import { useAuthStore } from '../stores/auth'
import { useRouter } from 'vue-router'
import { ref, onMounted } from 'vue'
import api from '@/services/api'

const authStore = useAuthStore()
const router = useRouter()

const profilePhoto = ref(null)

const loadProfile = async () => {
  try {
    const response = await api.get('/profile/me')
    profilePhoto.value = response.data.player?.photo_url || null
  } catch (err) {
  }
}

onMounted(() => {
  if (authStore.isAuthenticated) loadProfile()
})

const getPhotoUrl = (photoPath) => {
  if (!photoPath) return null
  if (photoPath.startsWith('http')) {
    return photoPath
  }
  const baseUrl = import.meta.env.VITE_API_BASE_URL.replace('/api/v1', '')
  return `${baseUrl}/${photoPath}`
}

const handleLogout = async () => {
  await authStore.logout()
  router.push('/login')
}
</script>