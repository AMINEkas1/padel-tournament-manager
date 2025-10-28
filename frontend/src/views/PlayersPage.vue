<template>
  <div class="container mx-auto px-4 py-8">
    <div class="flex justify-between items-center mb-6">
      <h1 class="text-3xl font-bold">Gestion des Joueurs</h1>
      <button 
        @click="openCreateModal"
        class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg flex items-center gap-2"
      >
        <span>+</span> Nouveau joueur
      </button>
    </div>

    <!-- Message de chargement -->
    <div v-if="loading" class="text-center py-8">
      <p class="text-gray-600">Chargement...</p>
    </div>

    <!-- Liste des joueurs -->
    <div v-else class="bg-white shadow rounded-lg overflow-hidden">
      <table class="min-w-full">
        <thead class="bg-gray-100">
          <tr>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Nom</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Prénom</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Entreprise</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Licence</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Compte</th>
            <th class="px-6 py-3 text-right text-xs font-medium text-gray-700 uppercase">Actions</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-200">
          <tr v-for="player in players" :key="player.id" class="hover:bg-gray-50">
            <td class="px-6 py-4 text-sm">{{ player.last_name }}</td>
            <td class="px-6 py-4 text-sm">{{ player.first_name }}</td>
            <td class="px-6 py-4 text-sm">{{ player.company }}</td>
            <td class="px-6 py-4 text-sm font-mono">{{ player.license_number }}</td>
            <td class="px-6 py-4 text-sm">
              <span v-if="player.has_account" class="text-green-600 font-semibold">✓ Oui</span>
              <span v-else class="text-gray-400">✗ Non</span>
            </td>
            <td class="px-6 py-4 text-right space-x-3">
              <button 
                @click="editPlayer(player)"
                class="text-blue-600 hover:text-blue-800 font-medium"
              >
                ✏️ Modifier
              </button>
              <button 
                @click="confirmDelete(player)"
                class="text-red-600 hover:text-red-800 font-medium"
              >
                🗑️ Supprimer
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      
      <div v-if="players.length === 0" class="text-center py-8 text-gray-500">
        Aucun joueur enregistré
      </div>
    </div>

    <!-- Modal de création/édition -->
    <div v-if="showModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-md">
        <h2 class="text-2xl font-bold mb-4">
          {{ editingPlayer ? 'Modifier' : 'Nouveau' }} joueur
        </h2>
        
        <form @submit.prevent="savePlayer">
          <div class="space-y-4">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Prénom *</label>
              <input 
                v-model="form.first_name" 
                type="text" 
                required
                class="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Jean"
              />
            </div>
            
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Nom *</label>
              <input 
                v-model="form.last_name" 
                type="text" 
                required
                class="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Dupont"
              />
            </div>
            
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Entreprise *</label>
              <input 
                v-model="form.company" 
                type="text" 
                required
                class="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Tech Corp"
              />
            </div>
            
            <div v-if="!editingPlayer">
              <label class="block text-sm font-medium text-gray-700 mb-1">N° de licence *</label>
              <input 
                v-model="form.license_number" 
                type="text" 
                required
                pattern="L[0-9]{6}" 
                placeholder="L123456"
                class="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono"
              />
              <p class="text-xs text-gray-500 mt-1">Format : LXXXXXX (ex: L123456)</p>
            </div>
            
            <div v-if="!editingPlayer">
              <label class="block text-sm font-medium text-gray-700 mb-1">Email *</label>
              <input 
                v-model="form.email" 
                type="email" 
                required
                class="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="jean.dupont@example.com"
              />
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Date de naissance</label>
              <input 
                v-model="form.birth_date" 
                type="date"
                class="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>
          
          <div v-if="error" class="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
            <p class="text-red-800 text-sm">{{ error }}</p>
          </div>
          
          <div class="flex justify-end space-x-3 mt-6">
            <button 
              type="button" 
              @click="closeModal"
              class="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-100"
            >
              Annuler
            </button>
            <button 
              type="submit"
              :disabled="saving"
              class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
            >
              {{ saving ? 'Enregistrement...' : 'Enregistrer' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/services/api'

const players = ref([])
const loading = ref(false)
const showModal = ref(false)
const editingPlayer = ref(null)
const saving = ref(false)
const error = ref('')

const form = ref({
  first_name: '',
  last_name: '',
  company: '',
  license_number: '',
  email: '',
  birth_date: ''
})

const loadPlayers = async () => {
  loading.value = true
  try {
    const response = await api.get('/players')
    players.value = response.data
  } catch (err) {
    console.error('Erreur chargement joueurs:', err)
    alert('Erreur lors du chargement des joueurs')
  } finally {
    loading.value = false
  }
}

const openCreateModal = () => {
  editingPlayer.value = null
  form.value = {
    first_name: '',
    last_name: '',
    company: '',
    license_number: '',
    email: '',
    birth_date: ''
  }
  error.value = ''
  showModal.value = true
}

const editPlayer = (player) => {
  editingPlayer.value = player
  form.value = {
    first_name: player.first_name,
    last_name: player.last_name,
    company: player.company,
    birth_date: player.birth_date || ''
  }
  error.value = ''
  showModal.value = true
}

const savePlayer = async () => {
  saving.value = true
  error.value = ''
  
  try {
    if (editingPlayer.value) {
      await api.put(`/players/${editingPlayer.value.id}`, form.value)
    } else {
      await api.post('/players', form.value)
    }
    await loadPlayers()
    closeModal()
  } catch (err) {
    error.value = err.response?.data?.detail || 'Erreur lors de la sauvegarde'
  } finally {
    saving.value = false
  }
}

const confirmDelete = async (player) => {
  if (!confirm(`Confirmer la suppression de ${player.first_name} ${player.last_name} ?`)) {
    return
  }
  
  try {
    await api.delete(`/players/${player.id}`)
    await loadPlayers()
  } catch (err) {
    alert(err.response?.data?.detail || 'Erreur lors de la suppression')
  }
}

const closeModal = () => {
  showModal.value = false
  editingPlayer.value = null
  error.value = ''
}

onMounted(() => {
  loadPlayers()
})
</script>