<template>
  <div class="container mx-auto px-4 py-8">
    <!-- Header -->
    <div class="flex justify-between items-center mb-6">
      <h1 class="text-3xl font-bold">Gestion des Matchs</h1>
      <button 
        @click="openCreateModal"
        class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg flex items-center gap-2"
      >
        <span>+</span> Nouveau match
      </button>
    </div>

    <!-- Table -->
    <div class="bg-white shadow rounded-lg overflow-hidden">
      <table class="min-w-full">
        <thead class="bg-gray-100">
          <tr>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Date</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Court</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Équipe 1</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Équipe 2</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Score</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Statut</th>
            <th class="px-6 py-3 text-right text-xs font-medium text-gray-700 uppercase">Actions</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-200">
          <tr v-for="match in matches" :key="match.id" class="hover:bg-gray-50">
            <td class="px-6 py-4 text-sm">{{ formatDateTime(match.date, match.time) }}</td>
            <td class="px-6 py-4 text-sm">{{ match.court_number }}</td>
            <td class="px-6 py-4 text-sm">{{ match.team1.company.name }}</td>
            <td class="px-6 py-4 text-sm">{{ match.team2.company.name }}</td>
            <td class="px-6 py-4 text-sm">{{ match.score_team1 }} - {{ match.score_team2 }}</td>
            <td class="px-6 py-4 text-sm">
              <span :class="statusBadge(match.status)">
                {{ match.status }}
              </span>
            </td>
            <td class="px-6 py-4 text-right space-x-3">
              <button @click="editMatch(match)" class="text-blue-600 hover:text-blue-800 font-medium">✏️ Modifier</button>
              <button @click="deleteMatch(match.id)" class="text-red-600 hover:text-red-800 font-medium">🗑️ Supprimer</button>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="matches.length === 0" class="text-center py-8 text-gray-500">
        Aucun match enregistré
      </div>
    </div>

    <!-- Modal -->
    <div v-if="showForm" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-md">
        <h2 class="text-2xl font-bold mb-4">{{ editingMatch ? 'Modifier' : 'Nouveau' }} match</h2>

        <MatchForm
          :match="editingMatch"
          @close="closeModal"
          @match-added="refreshMatches"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import MatchForm from './MatchForm.vue'

const matches = ref([])
const showForm = ref(false)
const editingMatch = ref(null)

const formatDateTime = (date, time) => {
  const full = new Date(`${date}T${time}`)
  return full.toLocaleString('fr-FR', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const statusBadge = (status) => {
  return {
    'px-2 py-1 rounded text-white text-xs font-bold': true,
    'bg-blue-500': status === 'A_VENIR',
    'bg-red-500': status === 'ANNULE',
    'bg-green-500': status === 'TERMINE'
  }
}

const refreshMatches = () => {
  axios.get('/api/v1/match/upcoming')
    .then(response => {
      matches.value = response.data
    })
    .catch(error => {
      console.error("Erreur lors du chargement des matchs :", error)
    })
}

const openCreateModal = () => {
  editingMatch.value = null
  showForm.value = true
}

const editMatch = (match) => {
  editingMatch.value = match
  showForm.value = true
}

const deleteMatch = async (id) => {
  if (confirm("Confirmer la suppression du match ?")) {
    try {
      await axios.delete(`/api/v1/match/matches/${id}`)
      refreshMatches()
    } catch (error) {
      console.error("Erreur lors de la suppression :", error)
    }
  }
}

const closeModal = () => {
  showForm.value = false
  editingMatch.value = null
}

onMounted(() => {
  refreshMatches()
})
</script>
